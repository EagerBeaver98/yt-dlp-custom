from yt_dlp import YoutubeDL
from yt_dlp.postprocessor.common import PostProcessor
from mutagen.mp4 import MP4


# read URLs — each line can be a single video link OR a full playlist link.
# yt-dlp automatically expands a playlist URL into all of its entries, so
# playlists you build manually just work by dropping the playlist URL in here.
URLS = []
with open('downloads.txt', 'r', encoding='utf-8') as f:
    for line in f:
        s = line.strip()
        if s:
            URLS.append(s)


def primary_artist(information):
    """Pick a single 'album artist' for tagging and foldering.

    Falls back to the channel/uploader name when a track has no artist
    metadata (common for plain YouTube videos vs. YouTube Music tracks).
    """
    artist = (information.get('artist') or '').split(',')[0].strip()
    return artist or information.get('uploader') or 'Unknown Artist'


def album_name(information):
    return information.get('album') or 'Unknown Album'


class FolderTagsPostProcessor(PostProcessor):
    """Runs before yt-dlp resolves the output filename, so it can stamp
    normalized artist/album fields onto the info dict. `outtmpl` below
    references these fields to build the Artist/Album/Track folder layout,
    and they're the same values MetadataPostProcessor later writes into
    the file's tags — so folder names and tags always agree.
    """

    def run(self, information):
        information['folder_artist'] = primary_artist(information)
        information['folder_album'] = album_name(information)
        return [], information


class MetadataPostProcessor(PostProcessor):
    def run(self, information):
        filepath = information.get('filepath') or information.get('filename')

        if filepath and filepath.endswith('.m4a'):
            print(f"[Metadata] Writing to {filepath}")
            try:
                album_artist = primary_artist(information)

                # Extract year from upload_date
                upload_date = information.get('upload_date')
                year = upload_date[:4] if upload_date and len(str(upload_date)) >= 4 else 'Unknown'

                audio = MP4(filepath)
                audio['\xa9ART'] = information.get('artist') or information.get('uploader')  # Artist tag
                audio['aART'] = album_artist  # Album Artist tag
                audio['\xa9alb'] = album_name(information)  # Album tag
                audio['\xa9nam'] = information.get('title')  # Title tag
                audio['\xa9day'] = year  # Year tag
                audio['\xa9gen'] = information.get('genre') or "Music"  # Genre tag
                # Track number tag: MP4 expects a list of tuples (track_number, total_tracks).
                track_num = information.get('playlist_index') or information.get('track_number') or 0
                try:
                    track_num = int(track_num)
                except Exception:
                    track_num = 0
                audio['trkn'] = [(track_num, 0)]

                audio.save()
                print(f"[Metadata] Embedded metadata: {information.get('title')}")
            except Exception as e:
                print(f"[ERROR] Failed to embed metadata: {e}")

        return [], information


ydl_opts = {
    # Artist/Album/Track nesting. folder_artist / folder_album are set by
    # FolderTagsPostProcessor (registered as a 'pre_process' hook below),
    # which runs before yt-dlp resolves this template.
    'outtmpl': "/media/garbage/Downloads/Music/%(folder_artist)s/%(folder_album)s/%(title)s.%(ext)s",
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
    # Register custom postprocessors:
    #  - FolderTagsPostProcessor runs early ('pre_process') so folder_artist/
    #    folder_album exist before yt-dlp resolves the output filename.
    #  - MetadataPostProcessor runs after conversion (default 'post_process'),
    #    once the .m4a file actually exists on disk.
    ydl.add_post_processor(FolderTagsPostProcessor(ydl), when='pre_process')
    ydl.add_post_processor(MetadataPostProcessor(ydl))
    for url in URLS:
        ydl.download([url])