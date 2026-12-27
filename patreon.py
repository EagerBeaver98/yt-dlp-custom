import re
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright
from yt_dlp import YoutubeDL
from yt_dlp.cookies import extract_cookies_from_browser

# Get Patreon post URLs from collection page
COLLECTION_URLS = []

with open('patreon-collection.txt', 'r', encoding='utf-8') as f:
    for line in f:
        s = line.strip()
        if s:
            COLLECTION_URLS.append(s)

ydl_opts = {
    'outtmpl': "media/garbage/Downloads/Patreon/Videos/%(title)s.%(ext)s",
    'format': 'bestvideo+bestaudio/best',
    'cookiesfrombrowser': ['firefox'],
    'remote_components': ['ejs:github'],
    'download_archive': "patreon-archive.txt",
}

def firefox_patreon_cookies():
    """Read the Patreon cookies from your Firefox profile, in Playwright format."""
    cookies = []
    for c in extract_cookies_from_browser('firefox'):
        if c.domain.endswith('patreon.com'):
            cookies.append({
                'name': c.name,
                'value': c.value or '',
                'domain': c.domain,
                'path': c.path,
                'secure': bool(c.secure),
            })
    return cookies


def extract_posts_from_collection(collection_url):
    """Return the post URLs on a Patreon collection page."""
    try:
        with sync_playwright() as p:
            browser = p.firefox.launch()
            context = browser.new_context(locale='en-US')
            context.add_cookies(firefox_patreon_cookies())  # use your login
            page = context.new_page()

            print(f"[Playwright] Loading collection page: {collection_url}")
            page.goto(collection_url, wait_until="domcontentloaded", timeout=60000)
            links = page.locator("a[href*='/posts/']")
            links.first.wait_for(timeout=30000)

            load_more = page.get_by_role("button", name=re.compile("load more|see more", re.I))
            while load_more.count() and load_more.last.is_visible():
                before = links.count()
                print("[Playwright] Clicking load more button...")
                load_more.last.click()
                page.wait_for_timeout(5000)
                if links.count() <= before:  # nothing new: prevent an endless loop
                    break

            posts = []
            for link in links.all():
                href = link.get_attribute('href')
                if href:
                    url = urljoin("https://www.patreon.com", href).split('?')[0].split('#')[0]
                    if url not in posts:
                        posts.append(url)

            browser.close()
        return posts

    except Exception as e:
        print(f"[ERROR] Playwright extraction failed: {e}")
        return []

for collection_url in COLLECTION_URLS:
    print(f"[Patreon] Extracting posts from collection: {collection_url}")
    
    # Extract collection ID from URL
    collection_id = collection_url.split('/collection/')[-1].split('?')[0].strip('/')
    
    # Create a modified ydl_opts with collection-specific folder
    ydl_opts_with_collection = ydl_opts.copy()
    
    
    # Try Playwright first (best method)
    posts = extract_posts_from_collection(collection_url)
    
    if posts:
        print(f"[Patreon] Found {len(posts)} posts in collection")
        for i, post_url in enumerate(posts, 1):
            ydl_opts_with_collection['outtmpl'] = f"/media/garbage/Downloads/Patreon/Videos/{collection_id}/{i} - %(title)s.%(ext)s"
            print(f"[Patreon] Downloading post {i}/{len(posts)}: {post_url}")
            try:
                with YoutubeDL(ydl_opts_with_collection) as ydl:
                    info = ydl.download([post_url])
                    print(f"[Patreon] Successfully downloaded post {i}/{len(posts)}")
            except Exception as e:
                print(f"[ERROR] Failed to download post {i}/{len(posts)} ({post_url}): {str(e)}")
                continue
    else:
        # yt-dlp cannot read collection pages, so there is no direct fallback.
        print(f"[ERROR] No posts found for {collection_url}. Check your Patreon login in Firefox.")