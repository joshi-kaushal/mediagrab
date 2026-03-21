"""
Download logic for all supported media sources.
"""

import asyncio
import re
from pathlib import Path
from typing import Any, Callable, Awaitable
import yt_dlp
import httpx

from config import (
    BGUTIL_POT_PROVIDER_URL,
    COOKIES_FILE,
    YOUTUBE_PO_TOKEN,
    YOUTUBE_VISITOR_DATA,
)


# Type alias for progress callback
ProgressCallback = Callable[[float, str, str, str], Awaitable[None]]


def build_base_ytdlp_opts(extra_opts: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Build shared yt-dlp options suitable for both local and Docker environments.
    Avoids brittle hardcoded player_client overrides and does not require cookies.
    """
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        # Force IPv4 to avoid IPv6 stalls/blackholes inside Docker containers
        "source_address": "0.0.0.0",
    }

    youtube_args: dict[str, list[str]] = {}
    extractor_args: dict[str, Any] = {}

    # Automated PO Token provider (bgutil-ytdlp-pot-provider sidecar in Docker)
    if BGUTIL_POT_PROVIDER_URL:
        extractor_args["youtubepot-bgutilhttp"] = {
            "base_url": [BGUTIL_POT_PROVIDER_URL]
        }
    elif YOUTUBE_PO_TOKEN:
        # Format manual token as yt-dlp expects: ["web.gvs+<token>"]
        token = (
            YOUTUBE_PO_TOKEN
            if "+" in YOUTUBE_PO_TOKEN
            else f"web.gvs+{YOUTUBE_PO_TOKEN}"
        )
        youtube_args["po_token"] = [token]
        if YOUTUBE_VISITOR_DATA:
            youtube_args["visitor_data"] = [YOUTUBE_VISITOR_DATA]

    if youtube_args:
        extractor_args["youtube"] = youtube_args
    if extractor_args:
        opts["extractor_args"] = extractor_args

    # Optional cookies file (only used if an actual file is explicitly provided)
    if COOKIES_FILE.is_file():
        opts["cookiefile"] = str(COOKIES_FILE)

    if extra_opts:
        opts.update(extra_opts)

    return opts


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
    """
    main_loop = asyncio.get_running_loop()
    current_item = {"index": 0, "total": 1, "title": ""}

    def _emit_progress(pct: float, speed: str, eta: str, track: str):
        try:
            asyncio.run_coroutine_threadsafe(
                progress_callback(pct, speed, eta, track),
                main_loop,
            )
        except Exception as e:
            print(f"[yt-dlp] Error dispatching progress callback: {e}")

    def progress_hook(d):
        """Sync hook called by yt-dlp in worker thread; dispatches to main loop."""
        status = d.get('status', 'unknown')

        if status == 'downloading':
            downloaded = d.get('downloaded_bytes') or 0
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            ansi_re = re.compile(r'\x1b\[[0-9;]*m')
            speed_str = ansi_re.sub('', d.get('_speed_str', '')).strip()
            eta_str = ansi_re.sub('', d.get('_eta_str', '')).strip()

            if total > 0:
                pct = min((downloaded / total) * 100.0, 100.0)
            else:
                progress_str = ansi_re.sub('', d.get('_percent_str', '0%')).strip()
                try:
                    pct = float(progress_str.replace('%', ''))
                except ValueError:
                    pct = 0.0

            info_dict = d.get('info_dict') or {}
            n_entries = info_dict.get('n_entries') or current_item['total']
            playlist_index = info_dict.get('playlist_index')

            filename = d.get('filename', '')
            if filename:
                current_item['title'] = info_dict.get('title') or Path(filename).stem

            if n_entries and n_entries > 1 and playlist_index:
                total_progress = ((playlist_index - 1) + (pct / 100.0)) / n_entries * 100.0
            else:
                total_progress = pct

            _emit_progress(total_progress, speed_str, eta_str, current_item['title'])

        elif status == 'finished':
            current_item['index'] += 1
            _emit_progress(100.0, "", "", current_item['title'])

        elif status == 'error':
            print(f"[yt-dlp] Error in progress hook: {d.get('error', 'Unknown error')}")

    ydl_opts = build_base_ytdlp_opts({
        "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
        "writethumbnail": False,
        "embedthumbnail": True,
        "addmetadata": True,
        "postprocessors": [],
        "progress_hooks": [progress_hook],
        "noprogress": True,
    })

    if mode == "audio":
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
    else:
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

    def _download() -> list[Path]:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # Collect actual final files after post-processing/merging
        return sorted(
            p for p in output_dir.iterdir()
            if p.is_file() and not p.name.endswith(('.part', '.ytdl'))
        )

    return await asyncio.to_thread(_download)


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
