"""
MediaGrab FastAPI backend.
Main application with all API endpoints.
"""

import asyncio
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Dict
import feedparser
import yt_dlp
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse

from config import (
    ALLOWED_ORIGINS,
    DAILY_DOWNLOAD_LIMIT,
    DOWNLOAD_DIR,
    JOB_TTL_SECONDS,
    MAX_CONCURRENT_DOWNLOADS,
    MAX_PLAYLIST_TRACKS,
    RATE_LIMIT_SALT,
    STATIC_DIR,
)
from rate_limit import DailyQuotaTracker, QuotaStatus, extract_client_ip, format_reset_window
from models import (
    DownloadRequest,
    MediaInfo,
    PodcastEpisode,
    JobStatus,
)
from detector import (
    AUDIO_ONLY_EXTRACTORS,
    detect_source,
    ensure_public_host,
    format_source_label,
    is_playlist_url,
    is_rss_feed_url,
    normalize_extractor_source,
)
from spotify import fetch_spotify_collection
from universal import (
    AuthWallError,
    detect_auth_wall,
    download_article,
    download_direct_file,
    download_gallery,
    fetch_article_info,
    fetch_gallery_info,
    probe_direct_media,
)
from downloader import (
    build_base_ytdlp_opts,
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

# Per-job Condition and monotonic version for SSE subscribers
job_conditions: Dict[str, asyncio.Condition] = {}
job_versions: Dict[str, int] = {}
job_updated_at: Dict[str, float] = {}

# Active download tasks (for cancellation)
active_tasks: Dict[str, asyncio.Task] = {}

# Background TTL cleanup task
cleanup_task: asyncio.Task | None = None

# Limit concurrent downloads
download_semaphore = asyncio.Semaphore(MAX_CONCURRENT_DOWNLOADS)

# Daily per-IP download quota (hashed IP in RAM)
quota_tracker = DailyQuotaTracker(limit=DAILY_DOWNLOAD_LIMIT, salt=RATE_LIMIT_SALT)


def _quota_headers(quota: QuotaStatus) -> dict[str, str]:
    return {
        "X-RateLimit-Limit": str(quota.limit),
        "X-RateLimit-Remaining": str(quota.remaining),
        "X-RateLimit-Reset": str(quota.reset_in_seconds),
    }


def purge_job_state(job_id: str) -> None:
    """Remove all in-memory state and downloaded files for a job."""
    job_dir = DOWNLOAD_DIR / job_id
    if job_dir.exists():
        shutil.rmtree(job_dir, ignore_errors=True)

    job_conditions.pop(job_id, None)
    job_versions.pop(job_id, None)
    job_updated_at.pop(job_id, None)
    jobs.pop(job_id, None)


def prune_expired_jobs_once(ttl_seconds: float | None = None) -> int:
    """Evict finished/errored jobs and orphaned download directories older than TTL."""
    ttl = JOB_TTL_SECONDS if ttl_seconds is None else ttl_seconds
    now_mono = time.monotonic()
    now_wall = time.time()
    removed = 0

    for job_id, job in list(jobs.items()):
        if job_id in active_tasks:
            continue
        if job.status not in ("done", "error"):
            continue
        last_update = job_updated_at.get(job_id, now_mono)
        if now_mono - last_update >= ttl:
            purge_job_state(job_id)
            removed += 1

    if DOWNLOAD_DIR.exists():
        for entry in DOWNLOAD_DIR.iterdir():
            if not entry.is_dir():
                continue
            job_id = entry.name
            if job_id in jobs or job_id in active_tasks:
                continue
            try:
                if now_wall - entry.stat().st_mtime >= ttl:
                    shutil.rmtree(entry, ignore_errors=True)
                    removed += 1
            except OSError:
                pass

    return removed


async def cleanup_expired_jobs() -> None:
    """Periodically prune expired job metadata and uncollected download files."""
    interval = max(1, min(60, JOB_TTL_SECONDS // 2))
    while True:
        await asyncio.sleep(interval)
        try:
            prune_expired_jobs_once()
        except Exception as e:
            print(f"Error during TTL cleanup: {e}")


async def notify_job_update(job_id: str) -> None:
    """Increment job version and wake any SSE subscribers waiting on this job."""
    job_updated_at[job_id] = time.monotonic()
    cond = job_conditions.get(job_id)
    if cond is None:
        return
    async with cond:
        job_versions[job_id] = job_versions.get(job_id, 0) + 1
        cond.notify_all()


@app.on_event("startup")
async def startup_event():
    """Check dependencies and initialize on startup."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "ffmpeg not found. Please install ffmpeg and ensure it's in your PATH.\n"
            "Installation instructions:\n"
            "  - Windows: Download from https://ffmpeg.org/download.html\n"
            "  - macOS: brew install ffmpeg\n"
            "  - Linux: sudo apt install ffmpeg (Ubuntu/Debian) or sudo yum install ffmpeg (RHEL/CentOS)"
        )

    DOWNLOAD_DIR.mkdir(exist_ok=True)

    print("✓ MediaGrab backend ready")
    print(f"✓ ffmpeg found at: {shutil.which('ffmpeg')}")
    print(f"✓ Download directory: {DOWNLOAD_DIR.absolute()}")

    deno_path = shutil.which("deno")
    if deno_path:
        print(f"✓ Deno JS runtime found at: {deno_path}")
    else:
        print("⚠ Deno not found on PATH - some YouTube formats may require a JS runtime")

    global cleanup_task
    cleanup_task = asyncio.create_task(cleanup_expired_jobs())


@app.on_event("shutdown")
async def shutdown_event():
    """Cancel background cleanup task on shutdown."""
    global cleanup_task
    if cleanup_task is not None and not cleanup_task.done():
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass
        cleanup_task = None


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {
        "name": "MediaGrab",
        "version": "2.0.0",
        "status": "running"
    }


@app.get("/api/quota")
async def get_quota(http_request: Request, response: Response) -> dict:
    """Return current daily download quota and playlist track cap."""
    client_ip = extract_client_ip(http_request)
    quota = quota_tracker.peek(client_ip)
    for k, v in _quota_headers(quota).items():
        response.headers[k] = v
    return {
        "limit": quota.limit,
        "used": quota.used,
        "remaining": quota.remaining,
        "reset_in_seconds": quota.reset_in_seconds,
        "max_playlist_tracks": MAX_PLAYLIST_TRACKS,
    }


@app.get("/api/info")
async def get_media_info(url: str) -> MediaInfo:
    """
    Get preview information about any media, gallery, file, or article URL.
    """
    try:
        source = detect_source(url)
        await ensure_public_host(url)
        is_playlist = is_playlist_url(url, source)

        # Single async HEAD probe for universal URLs (detects RSS feeds & direct files)
        if source == "universal":
            try:
                direct_info = await probe_direct_media(url)
                if direct_info == "podcast":
                    source = "podcast"
                    is_playlist = True
                elif direct_info is not None:
                    return direct_info
            except AuthWallError as exc:
                raise HTTPException(status_code=403, detail=str(exc))

        if source == "spotify":
            try:
                collection = await asyncio.wait_for(
                    fetch_spotify_collection(url),
                    timeout=12.0,
                )
            except asyncio.TimeoutError:
                raise HTTPException(
                    status_code=408,
                    detail="Request timeout - Spotify metadata took too long",
                )
            except ValueError as e:
                raise HTTPException(status_code=404, detail=str(e))
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to fetch Spotify info: {str(e)}",
                )

            if collection.is_playlist:
                return MediaInfo(
                    title=collection.title,
                    thumbnail=collection.thumbnail,
                    duration=None,
                    source="spotify",
                    source_label="Spotify",
                    media_kind="audio",
                    available_modes=["audio"],
                    is_playlist=True,
                    track_count=len(collection.tracks),
                    uploader=collection.uploader,
                )

            track = collection.tracks[0]
            duration = None
            if track.duration_ms:
                mins, secs = divmod(int(track.duration_ms // 1000), 60)
                duration = f"{mins}:{secs:02d}"

            return MediaInfo(
                title=track.display_name,
                thumbnail=collection.thumbnail,
                duration=duration,
                source="spotify",
                source_label="Spotify",
                media_kind="audio",
                available_modes=["audio"],
                is_playlist=False,
                track_count=None,
                uploader=collection.uploader,
            )

        if source == "podcast":
            try:
                feed = await asyncio.wait_for(
                    asyncio.to_thread(feedparser.parse, url),
                    timeout=8.0
                )

                title = feed.feed.get('title', 'Unknown Podcast')
                thumbnail = None
                if hasattr(feed.feed, 'image'):
                    thumbnail = feed.feed.image.get('href')

                episode_count = len(feed.entries)

                return MediaInfo(
                    title=title,
                    thumbnail=thumbnail,
                    duration=None,
                    source="podcast",
                    source_label="Podcast RSS",
                    media_kind="audio",
                    available_modes=["audio"],
                    is_playlist=True,
                    track_count=episode_count,
                )
            except asyncio.TimeoutError:
                raise HTTPException(status_code=408, detail="Podcast feed took too long to load")

        # Try yt-dlp across YouTube, SoundCloud, and 1,000+ supported sites
        ydl_opts = build_base_ytdlp_opts({
            "extract_flat": "in_playlist",
        })

        def _extract():
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(url, download=False)

        ytdlp_info = None
        ytdlp_error: Exception | None = None
        try:
            ytdlp_info = await asyncio.wait_for(
                asyncio.to_thread(_extract),
                timeout=25.0
            )
        except asyncio.TimeoutError:
            if source in ("youtube", "soundcloud"):
                raise HTTPException(status_code=408, detail="Request timeout - URL took too long to analyze")
        except Exception as exc:
            ytdlp_error = exc
            if source in ("youtube", "soundcloud"):
                auth_msg = detect_auth_wall(url, message=str(exc))
                if auth_msg:
                    raise HTTPException(status_code=403, detail=auth_msg)
                raise HTTPException(status_code=422, detail=str(exc))

        if ytdlp_info:
            raw_extractor = ytdlp_info.get("extractor_key") or ytdlp_info.get("extractor") or source
            norm_source = source if source in ("youtube", "soundcloud") else normalize_extractor_source(raw_extractor)
            label = format_source_label(norm_source, raw_extractor)
            entries = ytdlp_info.get("entries")
            is_collection = (
                is_playlist or (norm_source in ("youtube", "soundcloud") and "entries" in ytdlp_info)
            ) if entries is not None else False
            if entries is not None:
                valid_entries = [e for e in entries if e is not None]
                if valid_entries and (is_playlist or len(valid_entries) > 1 or ytdlp_info.get("_type") == "playlist"):
                    title = ytdlp_info.get("title") or f"{label} Collection"
                    thumbnail = ytdlp_info.get("thumbnail") or valid_entries[0].get("thumbnail")
                    uploader = ytdlp_info.get("uploader") or ytdlp_info.get("channel")
                    is_audio_only = norm_source in AUDIO_ONLY_EXTRACTORS
                    return MediaInfo(
                        title=title,
                        thumbnail=thumbnail,
                        duration=None,
                        source=norm_source,
                        source_label=label,
                        media_kind="audio" if is_audio_only else "video",
                        available_modes=["audio"] if is_audio_only else ["audio", "video"],
                        is_playlist=True,
                        track_count=len(valid_entries),
                        uploader=uploader,
                    )
                if len(valid_entries) == 1:
                    ytdlp_info = valid_entries[0]

            title = ytdlp_info.get("title") or "Unknown"
            thumbnail = ytdlp_info.get("thumbnail")
            duration_sec = ytdlp_info.get("duration")
            uploader = ytdlp_info.get("uploader") or ytdlp_info.get("channel")
            raw_desc = ytdlp_info.get("description")
            description = (
                raw_desc[:240] + "..." if raw_desc and len(raw_desc) > 240 else raw_desc
            )
            duration = None
            if duration_sec:
                mins, secs = divmod(int(duration_sec), 60)
                duration = f"{mins}:{secs:02d}"

            ext = str(ytdlp_info.get("ext") or "").lower()
            vcodec = ytdlp_info.get("vcodec")
            acodec = ytdlp_info.get("acodec")
            is_image = ext in ("jpg", "jpeg", "png", "webp", "gif", "svg", "bmp", "avif") or (
                vcodec == "none" and acodec == "none"
            )
            if is_image:
                return MediaInfo(
                    title=title,
                    thumbnail=thumbnail or ytdlp_info.get("url"),
                    duration=None,
                    source=norm_source,
                    source_label=label,
                    media_kind="gallery",
                    available_modes=["gallery"],
                    is_playlist=is_collection,
                    track_count=None,
                    uploader=uploader,
                    description=description,
                )

            is_audio_only = norm_source in AUDIO_ONLY_EXTRACTORS or (
                vcodec == "none" and acodec not in (None, "none")
            )
            return MediaInfo(
                title=title,
                thumbnail=thumbnail,
                duration=duration,
                source=norm_source,
                source_label=label,
                media_kind="audio" if is_audio_only else "video",
                available_modes=["audio"] if is_audio_only else ["audio", "video"],
                is_playlist=is_collection,
                track_count=None,
                uploader=uploader,
                description=description,
            )

        # Fallback 1 for universal URLs: gallery-dl (Instagram/X/Reddit/Imgur image posts)
        try:
            gallery_info = await fetch_gallery_info(url)
        except AuthWallError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        if gallery_info is not None:
            return gallery_info

        # If yt-dlp already reported an auth/bot wall (e.g. Instagram empty media or Reddit 403),
        # surface that directly instead of parsing a login/block page as a web article.
        if ytdlp_error is not None:
            auth_msg = detect_auth_wall(url, message=str(ytdlp_error))
            if auth_msg:
                raise HTTPException(status_code=403, detail=auth_msg)

        # Fallback 2 for universal URLs: Web Article extraction via trafilatura
        try:
            article_info = await fetch_article_info(url)
        except AuthWallError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        if article_info is not None:
            return article_info

        detail = str(ytdlp_error) if ytdlp_error else "Could not extract downloadable media or article content from this URL"
        raise HTTPException(status_code=422, detail=detail)
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing URL: {str(e)}")


@app.post("/api/download")
async def start_download(
    request: DownloadRequest,
    http_request: Request,
    response: Response,
) -> dict:
    """
    Start a download job in the background.
    """
    try:
        source = detect_source(request.url)
        await ensure_public_host(request.url)
        is_playlist = is_playlist_url(request.url, source)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    client_ip = extract_client_ip(http_request)
    allowed, quota = quota_tracker.consume(client_ip)
    headers = _quota_headers(quota)
    if not allowed:
        headers["Retry-After"] = str(quota.reset_in_seconds)
        reset_label = format_reset_window(quota.reset_in_seconds)
        raise HTTPException(
            status_code=429,
            detail=(
                f"Daily free limit of {quota.limit} downloads reached. "
                f"Resets in {reset_label}."
            ),
            headers=headers,
        )

    for k, v in headers.items():
        response.headers[k] = v

    # Generate job ID
    job_id = uuid.uuid4().hex[:8]
    
    # Create initial job status and SSE notifier
    jobs[job_id] = JobStatus(
        job_id=job_id,
        status="queued",
        progress=0.0,
        is_playlist=is_playlist,
        source=source,
    )
    job_conditions[job_id] = asyncio.Condition()
    job_versions[job_id] = 0
    job_updated_at[job_id] = time.monotonic()

    # Launch background task
    task = asyncio.create_task(run_download(job_id, request))
    active_tasks[job_id] = task
    
    return {
        "job_id": job_id,
        "quota": {
            "limit": quota.limit,
            "used": quota.used,
            "remaining": quota.remaining,
            "reset_in_seconds": quota.reset_in_seconds,
            "max_playlist_tracks": MAX_PLAYLIST_TRACKS,
        },
    }


@app.get("/api/events/{job_id}")
async def stream_job_events(job_id: str, request: Request):
    """
    Stream real-time JobStatus updates over Server-Sent Events (SSE).
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    def format_sse(job_status: JobStatus) -> str:
        return f"event: status\ndata: {job_status.model_dump_json()}\n\n"

    def cancelled_sse() -> str:
        return format_sse(
            JobStatus(
                job_id=job_id,
                status="error",
                progress=0.0,
                error="Download cancelled",
            )
        )

    async def event_generator():
        cond = job_conditions.get(job_id)
        last_version = job_versions.get(job_id, 0)
        job = jobs.get(job_id)
        if job is None:
            return

        # Emit initial snapshot immediately (handles late connect / reconnect)
        last_status = job.status
        last_sent_at = time.monotonic()
        yield format_sse(job)

        if job.status in ("done", "error") or cond is None:
            return

        throttle_seconds = 0.2

        while True:
            if await request.is_disconnected():
                break

            try:
                async with cond:
                    await asyncio.wait_for(
                        cond.wait_for(
                            lambda: job_versions.get(job_id, -1) != last_version
                            or job_id not in jobs
                        ),
                        timeout=15.0,
                    )
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"
                continue

            job = jobs.get(job_id)
            if job is None:
                yield cancelled_sse()
                break

            current_version = job_versions.get(job_id, last_version)

            # Throttle high-frequency progress ticks while flushing state changes immediately
            is_terminal = job.status in ("done", "error")
            status_changed = job.status != last_status
            elapsed = time.monotonic() - last_sent_at
            if not is_terminal and not status_changed and elapsed < throttle_seconds:
                await asyncio.sleep(throttle_seconds - elapsed)
                job = jobs.get(job_id)
                if job is None:
                    yield cancelled_sse()
                    break
                current_version = job_versions.get(job_id, current_version)
                is_terminal = job.status in ("done", "error")

            last_version = current_version
            last_status = job.status
            last_sent_at = time.monotonic()
            yield format_sse(job)

            if is_terminal:
                break

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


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
    
    # Get all files in the directory (recursive in case extractors nest files)
    files = sorted(f for f in job_dir.rglob("*") if f.is_file())
    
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
            filename=file_path.name,
            media_type="application/octet-stream",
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
        for entry in parsed_feed.entries[:MAX_PLAYLIST_TRACKS]:  # Cap episodes per feed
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

    # Notify any active SSE subscribers before removing the job
    jobs[job_id].status = "error"
    jobs[job_id].error = "Download cancelled"
    await notify_job_update(job_id)

    # Delete files and clean up job state
    purge_job_state(job_id)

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
            await notify_job_update(job_id)
        
        # Determine source and verify public target host
        source = detect_source(request.url)
        await ensure_public_host(request.url)
        if source == "universal" and request.mode == "audio" and await is_rss_feed_url(request.url):
            source = "podcast"
        is_playlist = is_playlist_url(request.url, source)

        job.source = source
        job.is_playlist = is_playlist

        async with download_semaphore:
            job.status = "downloading"
            await notify_job_update(job_id)

            files = []

            if request.mode == "article":
                files = await download_article(
                    request.url,
                    request.format,
                    output_dir,
                    progress_callback,
                )

            elif request.mode == "file":
                files = await download_direct_file(
                    request.url,
                    output_dir,
                    progress_callback,
                )

            elif request.mode == "gallery":
                from gallery_dl import extractor as gdl_extractor
                if gdl_extractor.find(request.url) is not None:
                    files = await download_gallery(
                        request.url,
                        output_dir,
                        progress_callback,
                    )
                else:
                    files = await download_direct_file(
                        request.url,
                        output_dir,
                        progress_callback,
                    )

            elif source == "spotify":
                files = await download_spotify(
                    request.url,
                    request.format if request.format in ("mp3", "flac", "m4a") else "mp3",
                    output_dir,
                    progress_callback
                )

            elif source == "podcast":
                # If URL is an RSS feed, download its episodes (up to 20); otherwise download direct audio URL
                parsed_feed = await asyncio.to_thread(feedparser.parse, request.url)
                ep_urls = []
                ep_titles = []
                for entry in getattr(parsed_feed, "entries", [])[:MAX_PLAYLIST_TRACKS]:
                    for enclosure in entry.get("enclosures", []):
                        if "audio" in enclosure.get("type", "") and enclosure.get("href"):
                            ep_urls.append(enclosure["href"])
                            ep_titles.append(entry.get("title", "Episode"))
                            break

                if ep_urls:
                    files = await download_podcast_feed(
                        request.url,
                        ep_urls,
                        output_dir,
                        progress_callback,
                        episode_titles=ep_titles,
                    )
                else:
                    files = await download_podcast_episode(
                        request.url,
                        output_dir,
                        progress_callback,
                        title="podcast_episode"
                    )

            else:
                files = await download_ytdlp(
                    request.url,
                    request.mode,
                    request.format if request.format in ("mp3", "flac", "m4a", "mp4") else ("mp3" if request.mode == "audio" else "mp4"),
                    request.quality,
                    output_dir,
                    progress_callback
                )

        if not files:
            raise Exception("No files were downloaded")

        # Update job with results
        job.progress = 100.0
        job.status = "done"
        job.is_playlist = job.is_playlist or len(files) > 1
        job.completed_tracks = len(files)
        job.total_tracks = len(files)
        
        # Set filename
        if len(files) == 1:
            job.filename = files[0].name
        else:
            job.filename = f"{source}_download"

        await notify_job_update(job_id)
        
    except asyncio.CancelledError:
        job.status = "error"
        job.error = "Download cancelled"
        await notify_job_update(job_id)
        # Clean up
        if output_dir.exists():
            shutil.rmtree(output_dir)
    
    except Exception as e:
        auth_msg = detect_auth_wall(request.url, message=str(e))
        job.status = "error"
        job.error = auth_msg or str(e)
        print(f"Download error for job {job_id}: {e}")
        await notify_job_update(job_id)
        # Clean up on error
        if output_dir.exists():
            shutil.rmtree(output_dir)
    
    finally:
        # Remove from active tasks
        if job_id in active_tasks:
            del active_tasks[job_id]


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend(full_path: str):
    """
    Serve built frontend static files and SPA fallback when STATIC_DIR is populated.
    Falls back to API status JSON at '/' when running backend-only in development.
    """
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")

    index_file = STATIC_DIR / "index.html"
    if index_file.is_file():
        if full_path:
            static_root = STATIC_DIR.resolve()
            candidate = (STATIC_DIR / full_path).resolve()
            if candidate.is_relative_to(static_root) and candidate.is_file():
                return FileResponse(candidate)
        return FileResponse(index_file)

    if not full_path:
        return {
            "name": "MediaGrab",
            "version": "2.0.0",
            "status": "running",
        }

    raise HTTPException(status_code=404, detail="Not found")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
