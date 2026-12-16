"""
Configuration settings for MediaGrab backend.
"""

import os
from pathlib import Path

# Directory where downloaded files are temporarily stored
DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Directory containing built frontend static assets (used in single-container deployment)
STATIC_DIR = Path(os.getenv("STATIC_DIR", "static"))

# Maximum number of concurrent downloads
MAX_CONCURRENT_DOWNLOADS = 3

# Retention time (in seconds) for finished/errored job state and uncollected files
JOB_TTL_SECONDS = int(os.getenv("JOB_TTL_SECONDS", "1800"))

# CORS allowed origins (restrict in production)
ALLOWED_ORIGINS = ["http://localhost:3000", "http://localhost:5173", "*"]
