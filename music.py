from yt_dlp import YoutubeDL
from yt_dlp.postprocessor.common import PostProcessor
from mutagen.mp4 import MP4


# read URLs
URLS = []
with open('downloads.txt', 'r', encoding='utf-8') as f:
    for line in f:
        s = line.strip()
        if s:
            URLS.append(s)

class MetadataPostProcessor(PostProcessor):
    def run(self, information):
        filepath = information.get('filepath') or information.get('filename')
        
        if filepath and filepath.endswith('.m4a'):
            print(f"[Metadata] Writing to {filepath}")
            try:
                # Extract artist
                album_artist = (information.get('artist') or '').split(',')[0].strip() or information.get('uploader')
                
                # Extract year from upload_date
                upload_date = information.get('upload_date')
                year = upload_date[:4] if upload_date and len(str(upload_date)) >= 4 else 'Unknown' 
                

                audio = MP4(filepath)
                audio['\xa9ART'] = information.get('artist') or information.get('uploader')  # Artist tag
                audio['aART'] = album_artist  # Album Artist tag
                audio['\xa9alb'] = information.get('album') or 'Unknown'  # Album tag
                audio['\xa9nam'] = information.get('title')  # Title tag
                audio['\xa9day'] = year  # Year tag
                audio['\xa9gen'] = information.get('genre') or "Music"  # Genre tag
                # Track number tag: MP4 expects a list of tuples (track_number, total_tracks).
                track_num = information.get('playlist_index') or 0
                try:
                    track_num = int(track_num)
                except Exception:
                    track_num = 0
                audio['trkn'] = [(track_num, 0)]

                #print(f"[CHECK] " + information.get('playlist_index') + "\n")

                audio.save()
                print(f"[Metadata] Embedded metadata: {information.get('title')}")
            except Exception as e:
                print(f"[ERROR] Failed to embed metadata: {e}")
        
        return [], information

ydl_opts = {
    'outtmpl': "E:/Downloads/Music/%(playlist)s/%(title)s.%(ext)s",
    'format': 'bestaudio/best',
    'postprocessors': [
        {
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'm4a',
            'preferredquality': '0',
        },
        {
            'key': 'EmbedThumbnail',
        }
    ],
    'cookiesfrombrowser': ['firefox'],
    #'cookies': './robots.txt',
    'remote_components': ['ejs:github'],
    'writethumbnail': True, # Ensure thumbnail is downloaded to disk
    'download_archive': "archive.txt",
    'ignoreerrors': True,
    # 'verbose': True,
}

with YoutubeDL(ydl_opts) as ydl:  # type: ignore
    # Register the custom postprocessor
    ydl.add_post_processor(MetadataPostProcessor(ydl))
    for url in URLS:
        ydl.download([url])
