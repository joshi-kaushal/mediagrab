"""
Download logic for all supported media sources.
"""

import asyncio
import re
from pathlib import Path
from typing import Callable, Awaitable
import yt_dlp
import httpx

from config import COOKIES_FILE, YOUTUBE_PO_TOKEN, YOUTUBE_VISITOR_DATA


# Type alias for progress callback
ProgressCallback = Callable[[float, str, str, str], Awaitable[None]]


async def download_ytdlp(
    url: str,
    mode: str,
    format: str,
    quality: str,
    output_dir: Path,
    progress_callback: ProgressCallback
) -> list[Path]:
    """
    Download media from YouTube or SoundCloud using yt-dlp.
    
    Args:
        url: The video/playlist URL
        mode: "audio" or "video"
        format: Audio format (mp3, flac, m4a) or video format (mp4)
        quality: Quality preset (best, 1080, 720, 480)
        output_dir: Directory to save files
        progress_callback: Async function to report progress
        
    Returns:
        List of Path objects for downloaded files
    """
    print("\n" + "="*80)
    print("🎬 STARTING YT-DLP DOWNLOAD")
    print("="*80)
    print(f"  URL:        {url}")
    print(f"  Mode:       {mode}")
    print(f"  Format:     {format}")
    print(f"  Quality:    {quality}")
    print(f"  Output Dir: {output_dir}")
    print("="*80 + "\n")
    
    downloaded_files = []
    current_item = {"index": 0, "total": 1, "title": ""}
    
    def progress_hook(d):
        """Sync hook called by yt-dlp, dispatches to async callback."""
        status = d.get('status', 'unknown')
        print(f"📊 Progress hook called: status={status}")
        
        if status == 'downloading':
            # Extract progress info
            progress_str = d.get('_percent_str', '0%').strip()
            speed_str = d.get('_speed_str', '').strip()
            eta_str = d.get('_eta_str', '').strip()
            
            # Parse percentage
            try:
                pct = float(progress_str.replace('%', ''))
            except:
                pct = 0.0
            
            # Get current track name
            filename = d.get('filename', '')
            if filename:
                current_item['title'] = Path(filename).stem
                print(f"  └─ Downloading: {current_item['title']} ({pct:.1f}% @ {speed_str}, ETA: {eta_str})")
            
            # For playlists, adjust progress based on current item
            if current_item['total'] > 1:
                base_progress = (current_item['index'] / current_item['total']) * 100
                item_progress = pct / current_item['total']
                total_progress = base_progress + item_progress
                print(f"  └─ Playlist progress: {current_item['index']+1}/{current_item['total']} = {total_progress:.1f}%")
            else:
                total_progress = pct
            
            # Call async callback (need to handle event loop)
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(
                        progress_callback(total_progress, speed_str, eta_str, current_item['title'])
                    )
            except Exception as e:
                print(f"  └─ ⚠️  Error in progress callback: {e}")
        
        elif status == 'finished':
            # File finished downloading, add to list
            filepath = Path(d['filename'])
            print(f"✅ Finished downloading: {filepath.name}")
            if filepath.exists():
                downloaded_files.append(filepath)
                print(f"  └─ File verified: {filepath} ({filepath.stat().st_size} bytes)")
            else:
                print(f"  └─ ⚠️  Warning: File not found after download!")
            current_item['index'] += 1
        
        elif status == 'error':
            print(f"❌ Error in progress hook: {d.get('error', 'Unknown error')}")
    
    # Configure yt-dlp options for production deployment
    ydl_opts = {
        "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
        "writethumbnail": False,
        "embedthumbnail": True,
        "addmetadata": True,
        "postprocessors": [],  # will be populated based on mode
        "progress_hooks": [progress_hook],
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,  # we handle progress ourselves
        # Android Creator client - works better in Docker
        "extractor_args": {"youtube": {"player_client": ["android_creator", "android", "web"]}},
    }
    
    print("🔧 YT-DLP Configuration:")
    print(f"  Output template: {ydl_opts['outtmpl']}")
    print(f"  Player client: android_creator (production mode)")
    
    # Add cookies if available
    if COOKIES_FILE.exists():
        print(f"🍪 Adding cookies: {COOKIES_FILE}")
        ydl_opts["cookiefile"] = str(COOKIES_FILE)
    
    # Add po_token if set (required for Docker/VPS)
    if YOUTUBE_PO_TOKEN and YOUTUBE_VISITOR_DATA:
        print("🔑 Using YouTube po_token for server deployment")
        ydl_opts["extractor_args"]["youtube"]["po_token"] = YOUTUBE_PO_TOKEN
        ydl_opts["extractor_args"]["youtube"]["visitor_data"] = YOUTUBE_VISITOR_DATA
    else:
        print("⚠️  No po_token set - may fail on VPS/Docker")
        print("   See: https://github.com/yt-dlp/yt-dlp/wiki/Extractors#po-token-guide")

    if mode == "audio":
        # Audio download configuration (EXACT same as script.py)
        ydl_opts["format"] = "bestaudio/best"
        ydl_opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": format,
                "preferredquality": "0",  # VBR best
            },
            {
                "key": "FFmpegMetadata",
                "add_metadata": True,
            },
            {
                "key": "EmbedThumbnail",
            },
        ]
        print(f"🎵 Audio mode: bestaudio/best codec={format}")
    else:
        # Video download configuration (EXACT same as script.py)
        if quality == "best":
            fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"
        else:
            fmt = (
                f"bestvideo[ext=mp4][height<={quality}]+bestaudio[ext=m4a]"
                f"/bestvideo[height<={quality}]+bestaudio"
                f"/best[height<={quality}]"
            )
        
        ydl_opts["format"] = fmt
        ydl_opts["merge_output_format"] = "mp4"
        ydl_opts["postprocessors"] = [
            {"key": "FFmpegMetadata", "add_metadata": True},
        ]
        print(f"🎥 Video mode: {fmt}")
    
    # Run download in thread pool (yt-dlp is sync)
    def _download():
        try:
            print("\n📡 Starting yt-dlp extraction...")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract info first to get playlist count
                print("  └─ Extracting metadata (no download)...")
                info = ydl.extract_info(url, download=False)
                
                if info:
                    print(f"  └─ ✅ Metadata extracted:")
                    print(f"      Title: {info.get('title', 'N/A')}")
                    print(f"      Uploader: {info.get('uploader', 'N/A')}")
                    print(f"      Duration: {info.get('duration', 'N/A')}s")
                    
                    if 'entries' in info:
                        # It's a playlist
                        current_item['total'] = len(info['entries'])
                        print(f"      Type: Playlist ({current_item['total']} items)")
                    else:
                        print(f"      Type: Single video")
                else:
                    print("  └─ ⚠️  Warning: No metadata returned!")
                
                # Now download
                print("\n⬇️  Starting actual download...")
                ydl.download([url])
                print(f"\n✅ Download completed! {len(downloaded_files)} file(s) downloaded")
                
                for i, filepath in enumerate(downloaded_files, 1):
                    print(f"  {i}. {filepath.name} ({filepath.stat().st_size:,} bytes)")
        
        except Exception as e:
            print(f"\n❌ ERROR in yt-dlp download:")
            print(f"  Type: {type(e).__name__}")
            print(f"  Message: {str(e)}")
            import traceback
            print(f"  Traceback:\n{traceback.format_exc()}")
            raise
        
        return downloaded_files
    
    print("\n🚀 Executing download in thread pool...\n")
    result = await asyncio.to_thread(_download)
    print(f"\n🎉 YT-DLP download function completed. Returning {len(result)} files.")
    print("="*80 + "\n")
    
    return result


async def download_spotify(
    url: str,
    format: str,
    output_dir: Path,
    progress_callback: ProgressCallback
) -> list[Path]:
    """
    Download music from Spotify using spotdl.
    
    Args:
        url: Spotify track/playlist/album URL
        format: Audio format (mp3, flac, m4a)
        output_dir: Directory to save files
        progress_callback: Async function to report progress
        
    Returns:
        List of Path objects for downloaded files
    """
    # Try to import spotdl Python API
    try:
        from spotdl import Spotdl
        
        # Use spotdl Python API
        spotdl = Spotdl(
            client_id="your_client_id",  # spotdl will use default if not provided
            client_secret="your_client_secret",
            audio_format=format,
            output=str(output_dir),
        )
        
        # Download songs
        songs = spotdl.search([url])
        
        total = len(songs)
        downloaded_files = []
        
        for i, song in enumerate(songs):
            # Report progress
            progress_pct = (i / total) * 100
            await progress_callback(progress_pct, "", "", song.name)
            
            # Download
            result = spotdl.download(song)
            if result:
                downloaded_files.append(Path(result))
        
        await progress_callback(100.0, "", "", "")
        return downloaded_files
    
    except ImportError:
        # Fallback to subprocess
        return await _download_spotify_subprocess(url, format, output_dir, progress_callback)


async def _download_spotify_subprocess(
    url: str,
    format: str,
    output_dir: Path,
    progress_callback: ProgressCallback
) -> list[Path]:
    """
    Fallback: Download Spotify using spotdl CLI.
    """
    # Get list of files before download
    files_before = set(output_dir.glob("*"))
    
    # Run spotdl command
    process = await asyncio.create_subprocess_exec(
        "spotdl",
        url,
        "--output", str(output_dir),
        "--format", format,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    
    current_track = ""
    
    # Parse stdout for progress
    async for line_bytes in process.stdout:
        line = line_bytes.decode('utf-8', errors='ignore').strip()
        
        # Try to extract track name and progress
        if "Downloading" in line or "Downloaded" in line:
            current_track = line
            await progress_callback(50.0, "", "", current_track)
    
    await process.wait()
    
    # Get new files
    files_after = set(output_dir.glob("*"))
    new_files = list(files_after - files_before)
    
    await progress_callback(100.0, "", "", "")
    return new_files


async def download_podcast_episode(
    url: str,
    output_dir: Path,
    progress_callback: ProgressCallback,
    title: str = "episode"
) -> list[Path]:
    """
    Download a single podcast episode.
    
    Args:
        url: Direct URL to MP3 file
        output_dir: Directory to save file
        progress_callback: Async function to report progress
        title: Episode title for filename
        
    Returns:
        List with one Path object
    """
    # Sanitize filename
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    output_path = output_dir / f"{safe_title}.mp3"
    
    async with httpx.AsyncClient(timeout=300.0) as client:
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(output_path, 'wb') as f:
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    f.write(chunk)
                    downloaded += len(chunk)
                    
                    if total_size > 0:
                        progress_pct = (downloaded / total_size) * 100
                        speed = f"{downloaded / 1024 / 1024:.1f} MB"
                        await progress_callback(progress_pct, speed, "", safe_title)
    
    # Try to write ID3 tags
    try:
        from mutagen.mp3 import MP3
        from mutagen.id3 import ID3, TIT2
        
        audio = MP3(output_path, ID3=ID3)
        audio.tags.add(TIT2(encoding=3, text=title))
        audio.save()
    except:
        pass  # Tags are optional
    
    return [output_path]


async def download_podcast_feed(
    feed_url: str,
    episode_urls: list[str],
    output_dir: Path,
    progress_callback: ProgressCallback,
    episode_titles: list[str] | None = None
) -> list[Path]:
    """
    Download multiple episodes from a podcast feed.
    
    Args:
        feed_url: RSS feed URL (not used, for reference)
        episode_urls: List of direct MP3 URLs to download
        output_dir: Directory to save files
        progress_callback: Async function to report progress
        episode_titles: Optional list of episode titles
        
    Returns:
        List of Path objects for all downloaded episodes
    """
    if episode_titles is None:
        episode_titles = [f"Episode {i+1}" for i in range(len(episode_urls))]
    
    all_files = []
    total = len(episode_urls)
    
    for i, (url, title) in enumerate(zip(episode_urls, episode_titles)):
        # Create per-episode callback that adjusts for overall progress
        async def episode_callback(pct, speed, eta, track):
            overall_progress = ((i + pct/100) / total) * 100
            await progress_callback(overall_progress, speed, eta, f"{i+1}/{total}: {track}")
        
        files = await download_podcast_episode(url, output_dir, episode_callback, title)
        all_files.extend(files)
    
    return all_files
