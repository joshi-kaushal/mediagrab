"""
Pydantic models for MediaGrab API.
"""

from pydantic import BaseModel
from typing import Literal


class DownloadRequest(BaseModel):
    """Request body for initiating a download."""
    url: str
    mode: Literal["audio", "video"]
    format: Literal["mp3", "flac", "m4a", "mp4"]
    quality: Literal["best", "1080", "720", "480"] = "best"


class MediaInfo(BaseModel):
    """Preview information about a media URL."""
    title: str
    thumbnail: str | None
    duration: str | None       # formatted "3:42"
    source: str                # "youtube" | "spotify" | "soundcloud" | "podcast"
    is_playlist: bool
    track_count: int | None    # None for single items
    uploader: str | None = None
    description: str | None = None


class PodcastEpisode(BaseModel):
    """Information about a single podcast episode."""
    title: str
    url: str                   # direct MP3 enclosure URL
    date: str
    duration: str | None
    description: str | None


class JobStatus(BaseModel):
    """Status information for a download job."""
    job_id: str
    status: Literal["queued", "downloading", "processing", "zipping", "done", "error"]
    progress: float            # 0.0 to 100.0
    speed: str = ""            # "1.2 MiB/s"
    eta: str = ""              # "00:42"
    current_track: str = ""    # for playlists, current item name
    total_tracks: int = 0
    completed_tracks: int = 0
    filename: str | None = None
    is_playlist: bool = False
    error: str | None = None
    source: str = ""
