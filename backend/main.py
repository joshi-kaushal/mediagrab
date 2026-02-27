"""
MediaGrab FastAPI backend.
Main application with all API endpoints.
"""

import asyncio
import shutil
import uuid
from pathlib import Path
from typing import Dict
import feedparser
import yt_dlp
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse

from config import DOWNLOAD_DIR, ALLOWED_ORIGINS, COOKIES_FILE, YOUTUBE_PO_TOKEN, YOUTUBE_VISITOR_DATA
from models import (
    DownloadRequest,
    MediaInfo,
    PodcastEpisode,
    JobStatus,
)
from detector import detect_source, is_playlist_url
from downloader import (
    download_ytdlp,
    download_spotify,
    download_podcast_episode,
    download_podcast_feed,
)
from zipper import stream_zip


# FastAPI app
app = FastAPI(title="MediaGrab", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job store
jobs: Dict[str, JobStatus] = {}

# Active download tasks (for cancellation)
active_tasks: Dict[str, asyncio.Task] = {}


@app.on_event("startup")
async def startup_event():
    """Check dependencies and initialize on startup."""
    # Check for ffmpeg
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "ffmpeg not found. Please install ffmpeg and ensure it's in your PATH.\n"
            "Installation instructions:\n"
            "  - Windows: Download from https://ffmpeg.org/download.html\n"
            "  - macOS: brew install ffmpeg\n"
            "  - Linux: sudo apt install ffmpeg (Ubuntu/Debian) or sudo yum install ffmpeg (RHEL/CentOS)"
        )
    
    # Create downloads directory
    DOWNLOAD_DIR.mkdir(exist_ok=True)
    
    print("✓ MediaGrab backend ready")
    print(f"✓ ffmpeg found at: {shutil.which('ffmpeg')}")
    print(f"✓ Download directory: {DOWNLOAD_DIR.absolute()}")
    
    # Check for cookies file
    if COOKIES_FILE.exists():
        print(f"✓ YouTube cookies loaded from: {COOKIES_FILE.absolute()}")
    else:
        print("⚠ No cookies.txt found - YouTube downloads may fail with bot detection")
        print("  See COOKIES_HOWTO.md for instructions on exporting cookies")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "MediaGrab",
        "version": "2.0.0",
        "status": "running"
    }


@app.get("/api/info")
async def get_media_info(url: str) -> MediaInfo:
    """
    Get preview information about a media URL without downloading.
    
    Args:
        url: The media URL to analyze
        
    Returns:
        MediaInfo object with title, thumbnail, duration, etc.
        
    Raises:
        HTTPException: If URL is invalid or unsupported
    """
    try:
        source = detect_source(url)
        is_playlist = is_playlist_url(url, source)
        print("------------------------------- Source and is_playlist -------------------------------")
        if source in ["youtube", "soundcloud"]:
            # Use yt-dlp to extract info
            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
                "extract_flat": True,  # fast — don't download, just list
                # Android Creator client bypasses bot detection
                "extractor_args": {"youtube": {"player_client": ["android_creator", "android", "web"]}},
            }
            
            # Add cookies if available
            if COOKIES_FILE.exists():
                ydl_opts["cookiefile"] = str(COOKIES_FILE)
            
            # Add po_token if set (required for Docker/VPS deployments)
            if YOUTUBE_PO_TOKEN and YOUTUBE_VISITOR_DATA:
                ydl_opts["extractor_args"]["youtube"]["po_token"] = YOUTUBE_PO_TOKEN
                ydl_opts["extractor_args"]["youtube"]["visitor_data"] = YOUTUBE_VISITOR_DATA
                print("[INFO] Using YouTube po_token for server deployment")
            
            def _extract():
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    return ydl.extract_info(url, download=False)
            
            # Run in thread pool with timeout
            try:
                info = await asyncio.wait_for(
                    asyncio.to_thread(_extract),
                    timeout=8.0
                )
            except asyncio.TimeoutError:
                raise HTTPException(status_code=408, detail="Request timeout - URL took too long to analyze")
            
            if is_playlist and 'entries' in info:
                # Playlist
                title = info.get('title', 'Unknown Playlist')
                thumbnail = info.get('thumbnail')
                track_count = len(info['entries'])
                
                return MediaInfo(
                    title=title,
                    thumbnail=thumbnail,
                    duration=None,
                    source=source,
                    is_playlist=True,
                    track_count=track_count,
                )
            else:
                # Single video/track
                title = info.get('title', 'Unknown')
                thumbnail = info.get('thumbnail')
                duration_sec = info.get('duration')
                
                # Format duration
                if duration_sec:
                    mins, secs = divmod(int(duration_sec), 60)
                    duration = f"{mins}:{secs:02d}"
                else:
                    duration = None
                
                return MediaInfo(
                    title=title,
                    thumbnail=thumbnail,
                    duration=duration,
                    source=source,
                    is_playlist=False,
                    track_count=None,
                )
        
        elif source == "spotify":
            # Use spotdl to get track information
            try:
                from spotdl import Spotdl
                
                def _get_spotify_info():
                    spotdl = Spotdl(
                        client_id="your_client_id",  # spotdl will use default
                        client_secret="your_client_secret",
                    )
                    songs = spotdl.search([url])
                    return songs
                
                # Run in thread pool with timeout
                try:
                    songs = await asyncio.wait_for(
                        asyncio.to_thread(_get_spotify_info),
                        timeout=10.0
                    )
                except asyncio.TimeoutError:
                    raise HTTPException(status_code=408, detail="Request timeout - Spotify API took too long")
                
                if not songs:
                    raise HTTPException(status_code=404, detail="No tracks found for this Spotify URL")
                
                if is_playlist or len(songs) > 1:
                    # Playlist/Album
                    first_song = songs[0]
                    # Try to get album/playlist name
                    if hasattr(first_song, 'album_name'):
                        title = first_song.album_name
                    elif hasattr(first_song, 'list_name'):
                        title = first_song.list_name
                    else:
                        title = f"Spotify Collection ({len(songs)} tracks)"
                    
                    # Get cover art from first song
                    thumbnail = getattr(first_song, 'cover_url', None)
                    
                    return MediaInfo(
                        title=title,
                        thumbnail=thumbnail,
                        duration=None,
                        source="spotify",
                        is_playlist=True,
                        track_count=len(songs),
                    )
                else:
                    # Single track
                    song = songs[0]
                    title = f"{song.artist} - {song.name}"
                    thumbnail = getattr(song, 'cover_url', None)
                    
                    # Duration in seconds
                    duration_sec = getattr(song, 'duration', None)
                    if duration_sec:
                        mins, secs = divmod(int(duration_sec), 60)
                        duration = f"{mins}:{secs:02d}"
                    else:
                        duration = None
                    
                    return MediaInfo(
                        title=title,
                        thumbnail=thumbnail,
                        duration=duration,
                        source="spotify",
                        is_playlist=False,
                        track_count=None,
                    )
                    
            except ImportError:
                # Fallback if spotdl not available
                raise HTTPException(
                    status_code=500, 
                    detail="spotdl not installed. Install with: pip install spotdl"
                )
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to fetch Spotify info: {str(e)}"
                )
        
        elif source == "podcast":
            # Parse the RSS feed
            try:
                feed = await asyncio.wait_for(
                    asyncio.to_thread(feedparser.parse, url),
                    timeout=8.0
                )
                
                title = feed.feed.get('title', 'Unknown Podcast')
                thumbnail = None
                
                # Try to get podcast image
                if hasattr(feed.feed, 'image'):
                    thumbnail = feed.feed.image.get('href')
                
                episode_count = len(feed.entries)
                
                return MediaInfo(
                    title=title,
                    thumbnail=thumbnail,
                    duration=None,
                    source="podcast",
                    is_playlist=True,
                    track_count=episode_count,
                )
            
            except asyncio.TimeoutError:
                raise HTTPException(status_code=408, detail="Podcast feed took too long to load")
        
        else:
            raise HTTPException(status_code=422, detail=f"Unsupported source: {source}")
    
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing URL: {str(e)}")


@app.post("/api/download")
async def start_download(request: DownloadRequest) -> dict:
    """
    Start a download job in the background.
    
    Args:
        request: DownloadRequest with URL and options
        
    Returns:
        Dictionary with job_id
    """
    # Generate job ID
    job_id = uuid.uuid4().hex[:8]
    
    try:
        source = detect_source(request.url)
        is_playlist = is_playlist_url(request.url, source)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    
    # Create initial job status
    jobs[job_id] = JobStatus(
        job_id=job_id,
        status="queued",
        progress=0.0,
        is_playlist=is_playlist,
        source=source,
    )
    
    # Launch background task
    task = asyncio.create_task(run_download(job_id, request))
    active_tasks[job_id] = task
    
    return {"job_id": job_id}


@app.get("/api/status/{job_id}")
async def get_job_status(job_id: str) -> JobStatus:
    """
    Get the current status of a download job.
    
    Args:
        job_id: The job identifier
        
    Returns:
        JobStatus object
        
    Raises:
        HTTPException: If job_id not found
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return jobs[job_id]


@app.get("/api/file/{job_id}")
async def download_file(job_id: str, background_tasks: BackgroundTasks):
    """
    Download the completed file(s) for a job.
    Returns a single file or a streaming ZIP for playlists.
    
    Args:
        job_id: The job identifier
        background_tasks: FastAPI background tasks
        
    Returns:
        FileResponse or StreamingResponse
        
    Raises:
        HTTPException: If job not found or not ready
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    
    if job.status != "done":
        raise HTTPException(status_code=409, detail=f"Job not ready. Current status: {job.status}")
    
    # Get the job's download directory
    job_dir = DOWNLOAD_DIR / job_id
    
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Download files not found")
    
    # Get all files in the directory
    files = list(job_dir.glob("*"))
    files = [f for f in files if f.is_file()]
    
    if not files:
        raise HTTPException(status_code=404, detail="No files found")
    
    # Sanitize filename
    safe_filename = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in (job.filename or "download"))
    
    if len(files) > 1 or job.is_playlist:
        # Multiple files or playlist: return ZIP
        zip_filename = f"{safe_filename}.zip"
        
        return StreamingResponse(
            stream_zip(files, zip_filename),
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{zip_filename}"'
            }
        )
    else:
        # Single file: return directly
        file_path = files[0]
        
        # Delete file after sending
        def cleanup():
            try:
                if file_path.exists():
                    file_path.unlink()
                if job_dir.exists():
                    shutil.rmtree(job_dir)
            except Exception as e:
                print(f"Error cleaning up {job_id}: {e}")
        
        background_tasks.add_task(cleanup)
        
        return FileResponse(
            file_path,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{file_path.name}"'
            }
        )


@app.get("/api/episodes")
async def get_podcast_episodes(feed: str) -> list[PodcastEpisode]:
    """
    Get list of episodes from a podcast RSS feed.
    
    Args:
        feed: RSS feed URL
        
    Returns:
        List of PodcastEpisode objects (max 20 most recent)
    """
    try:
        parsed_feed = await asyncio.to_thread(feedparser.parse, feed)
        
        episodes = []
        for entry in parsed_feed.entries[:20]:  # Limit to 20 most recent
            # Find the audio enclosure
            enclosure_url = None
            for enclosure in entry.get('enclosures', []):
                if 'audio' in enclosure.get('type', ''):
                    enclosure_url = enclosure.get('href')
                    break
            
            if not enclosure_url:
                continue
            
            # Parse date
            date_str = entry.get('published', entry.get('updated', ''))
            
            # Parse duration if available
            duration = entry.get('itunes_duration', None)
            
            # Get description
            description = entry.get('summary', entry.get('description', ''))
            if len(description) > 200:
                description = description[:200] + "..."
            
            episodes.append(PodcastEpisode(
                title=entry.get('title', 'Untitled'),
                url=enclosure_url,
                date=date_str,
                duration=duration,
                description=description,
            ))
        
        return episodes
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error parsing feed: {str(e)}")


@app.delete("/api/job/{job_id}", status_code=204)
async def delete_job(job_id: str):
    """
    Cancel and delete a job.
    
    Args:
        job_id: The job identifier
        
    Raises:
        HTTPException: If job not found
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Cancel the task if it's running
    if job_id in active_tasks:
        task = active_tasks[job_id]
        if not task.done():
            task.cancel()
        del active_tasks[job_id]
    
    # Delete files
    job_dir = DOWNLOAD_DIR / job_id
    if job_dir.exists():
        shutil.rmtree(job_dir)
    
    # Remove from jobs dict
    del jobs[job_id]
    
    return None


async def run_download(job_id: str, request: DownloadRequest):
    """
    Background task that executes the download.
    Updates the job status throughout the process.
    
    Args:
        job_id: The job identifier
        request: The download request parameters
    """
    job = jobs[job_id]
    output_dir = DOWNLOAD_DIR / job_id
    output_dir.mkdir(exist_ok=True)
    
    try:
        # Progress callback
        async def progress_callback(pct: float, speed: str, eta: str, current_track: str):
            job.progress = pct
            job.speed = speed
            job.eta = eta
            job.current_track = current_track
            
            # Update status based on progress
            if pct < 100:
                job.status = "downloading"
            else:
                job.status = "processing"
        
        # Determine source
        source = detect_source(request.url)
        is_playlist = is_playlist_url(request.url, source)
        
        job.source = source
        job.is_playlist = is_playlist
        job.status = "downloading"
        
        # Download based on source
        files = []
        
        if source in ["youtube", "soundcloud"]:
            files = await download_ytdlp(
                request.url,
                request.mode,
                request.format,
                request.quality,
                output_dir,
                progress_callback
            )
        
        elif source == "spotify":
            files = await download_spotify(
                request.url,
                request.format,
                output_dir,
                progress_callback
            )
        
        elif source == "podcast":
            # For podcast, we'd need episode URLs
            # This would typically be called with specific episode URLs from the frontend
            # For now, assume it's a single episode URL or handle feed
            files = await download_podcast_episode(
                request.url,
                output_dir,
                progress_callback,
                title="podcast_episode"
            )
        
        if not files:
            raise Exception("No files were downloaded")
        
        # Update job with results
        job.progress = 100.0
        job.status = "done"
        job.completed_tracks = len(files)
        job.total_tracks = len(files)
        
        # Set filename
        if len(files) == 1:
            job.filename = files[0].name
        else:
            job.filename = f"{source}_download"
        
    except asyncio.CancelledError:
        job.status = "error"
        job.error = "Download cancelled"
        # Clean up
        if output_dir.exists():
            shutil.rmtree(output_dir)
    
    except Exception as e:
        job.status = "error"
        job.error = str(e)
        print(f"Download error for job {job_id}: {e}")
        # Clean up on error
        if output_dir.exists():
            shutil.rmtree(output_dir)
    
    finally:
        # Remove from active tasks
        if job_id in active_tasks:
            del active_tasks[job_id]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
