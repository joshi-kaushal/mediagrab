"""
Configuration settings for MediaGrab backend.
"""

import os
from pathlib import Path

# Directory where downloaded files are temporarily stored
DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Automated PO Token provider URL (bgutil-ytdlp-pot-provider sidecar in Docker).
# Leave empty when running locally unless a local provider is running on port 4416.
BGUTIL_POT_PROVIDER_URL = os.getenv("BGUTIL_POT_PROVIDER_URL", "").strip()

# Optional manual YouTube po_token/visitor_data (not needed when bgutil sidecar is active)
YOUTUBE_PO_TOKEN = os.getenv("YOUTUBE_PO_TOKEN", "").strip()
YOUTUBE_VISITOR_DATA = os.getenv("YOUTUBE_VISITOR_DATA", "").strip()

# Optional cookies path (disabled by default; personal Google cookies are not required)
COOKIES_FILE = Path(os.getenv("COOKIES_FILE", "cookies.txt"))

# Maximum number of concurrent downloads
MAX_CONCURRENT_DOWNLOADS = 3

# CORS allowed origins (restrict in production)
ALLOWED_ORIGINS = ["http://localhost:3000", "http://localhost:5173", "*"]
