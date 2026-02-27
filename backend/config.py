"""
Configuration settings for MediaGrab backend.
"""

import os
from pathlib import Path

# Directory where downloaded files are temporarily stored
DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Cookies file for YouTube authentication (helps bypass bot detection)
COOKIES_FILE = Path("cookies.txt")

# YouTube po_token and visitor_data (required for Docker/VPS deployments)
# Get these from: https://github.com/yt-dlp/yt-dlp/wiki/Extractors#po-token-guide
# Or set as environment variables: YOUTUBE_PO_TOKEN and YOUTUBE_VISITOR_DATA
YOUTUBE_PO_TOKEN = os.getenv("YOUTUBE_PO_TOKEN", "")
YOUTUBE_VISITOR_DATA = os.getenv("YOUTUBE_VISITOR_DATA", "")

# Maximum number of concurrent downloads
MAX_CONCURRENT_DOWNLOADS = 3

# CORS allowed origins (restrict in production)
ALLOWED_ORIGINS = ["http://localhost:3000", "http://localhost:5173", "*"]
