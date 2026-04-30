from yt_dlp import YoutubeDL
from bs4 import BeautifulSoup

# Get Patreon post URLs from collection page
COLLECTION_URLS = []

with open('patreon-collection.txt', 'r', encoding='utf-8') as f:
    for line in f:
        s = line.strip()
        if s:
            COLLECTION_URLS.append(s)

ydl_opts = {
    'outtmpl': "E:/Downloads/Patreon/Videos/%(title)s.%(ext)s",
    'format': 'bestvideo+bestaudio/best',
    'cookiesfrombrowser': ['firefox'],
    'remote_components': ['ejs:github'],
    'download_archive': "patreon-archive.txt",
}

def extract_posts_from_collection(collection_url):
    """
    Extract post URLs from a Patreon collection by using Firefox browser automation.
    Falls back to manual URL construction if needed.
    """
    try:
        from playwright.sync_api import sync_playwright
        import time
        
        posts = []
        with sync_playwright() as p:
            browser = p.firefox.launch()
            page = browser.new_page()
            
            print(f"[Playwright] Loading collection page: {collection_url}")
            page.goto(collection_url, wait_until="networkidle")
            time.sleep(5)  # Wait for JavaScript to render
            
            # Click the "Load More" button until all posts are loaded
            load_more_button_selector = "button.cm-dMgEsi.cm-bhJuFu.cm-bcdZOb.cm-bephWK.cm-lCfmZu.cm-DFAJDB.cm-zbhPFN.cm-dupTbP.cm-UsNHpA.cm-TOsLDU"
            while True:
                button = page.query_selector(load_more_button_selector)
                if not button:
                    print("[Playwright] No more load buttons found. All posts loaded.")
                    break
                
                print("[Playwright] Clicking load more button...")
                try:
                    button.click()
                    page.wait_for_load_state("networkidle", timeout=10000)
                    time.sleep(5)  # Brief pause between clicks
                except Exception as e:
                    print(f"[Playwright] Button click failed or timed out: {str(e)}")
                    break
            
            # Get all links that point to posts
            links = page.query_selector_all("a[href*='/posts/']")
            
            for link in links:
                href = link.get_attribute('href')
                if href and '/posts/' in href:
                    # Extract the full URL
                    if href.startswith('http'):
                        post_url = href.split('?')[0]  # Remove query params
                    else:
                        post_url = f"https://www.patreon.com{href.split('?')[0]}"
                    
                    if post_url not in posts:
                        posts.append(post_url)
            
            browser.close()
        
        return posts
        
    except ImportError:
        print("[WARNING] Playwright not installed. Install with: pip install playwright")
        print("[WARNING] Then run: playwright install firefox")
        return []
    except Exception as e:
        print(f"[ERROR] Playwright extraction failed: {str(e)}")
        return []

for collection_url in COLLECTION_URLS:
    print(f"[Patreon] Extracting posts from collection: {collection_url}")
    
    # Extract collection ID from URL
    collection_id = collection_url.split('/collection/')[-1]
    
    # Create a modified ydl_opts with collection-specific folder
    ydl_opts_with_collection = ydl_opts.copy()
    
    
    # Try Playwright first (best method)
    posts = extract_posts_from_collection(collection_url)
    
    if posts:
        print(f"[Patreon] Found {len(posts)} posts in collection")
        for i, post_url in enumerate(posts, 1):
            ydl_opts_with_collection['outtmpl'] = f"E:/Downloads/Patreon/Videos/{collection_id}/{i} - %(title)s.%(ext)s"
            print(f"[Patreon] Downloading post {i}/{len(posts)}: {post_url}")
            try:
                with YoutubeDL(ydl_opts_with_collection) as ydl:
                    info = ydl.download([post_url])
                    print(f"[Patreon] Successfully downloaded post {i}/{len(posts)}")
            except Exception as e:
                print(f"[ERROR] Failed to download post {i}/{len(posts)} ({post_url}): {str(e)}")
                continue
    else:
        print(f"[ERROR] Could not extract posts. Trying direct download...")
        try:
            with YoutubeDL(ydl_opts_with_collection) as ydl:
                ydl.download([collection_url])
        except Exception as e:
            print(f"[ERROR] Direct download also failed: {str(e)}")
            print(f"[HINT] Install Playwright with: pip install playwright")
            print(f"[HINT] Then run: playwright install firefox")
