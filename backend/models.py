"""
Pydantic models for MediaGrab API.
"""

from typing import Literal
from pydantic import BaseModel, Field

MediaKind = Literal["video", "audio", "gallery", "article", "file"]
DownloadMode = Literal["audio", "video", "gallery", "article", "file"]
DownloadFormat = Literal[
    "mp3",
    "flac",
    "m4a",
    "mp4",
    "original",
    "md",
    "html",
    "txt",
]


class DownloadRequest(BaseModel):
    """Request body for initiating a download."""
    url: str
    mode: DownloadMode
    format: DownloadFormat = "original"
    quality: Literal["best", "1080", "720", "480"] = "best"


class MediaInfo(BaseModel):
    """Preview information about any media or web URL."""
    title: str
    thumbnail: str | None = None
    duration: str | None = None       # formatted "3:42"
    source: str                       # normalized slug e.g. "youtube", "instagram", "article", "direct"
    source_label: str | None = None   # human-friendly label e.g. "X (Twitter)", "Web Article"
    media_kind: MediaKind = "video"
    available_modes: list[DownloadMode] = Field(default_factory=lambda: ["audio", "video"])
    is_playlist: bool = False
    track_count: int | None = None    # None for single items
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
    progress: float = 0.0      # 0.0 to 100.0
    speed: str = ""            # "1.2 MiB/s"
    eta: str = ""              # "00:42"
    current_track: str = ""    # for playlists/galleries, current item name
    total_tracks: int = 0
    completed_tracks: int = 0
    filename: str | None = None
    is_playlist: bool = False
    error: str | None = None
    source: str = ""
