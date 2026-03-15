#!/usr/bin/env python3
"""Quick test to see if yt-dlp works inside Docker without cookies."""
import os
import yt_dlp

print("Testing YouTube access from Docker...")

ydl_opts = {
    "quiet": True,
    "no_warnings": True,
    "extract_flat": "in_playlist",
    "source_address": "0.0.0.0",
}

bgutil_url = os.getenv("BGUTIL_POT_PROVIDER_URL", "http://pot-provider:4416")
if bgutil_url:
    ydl_opts["extractor_args"] = {
        "youtubepot-bgutilhttp": {"base_url": [bgutil_url]}
    }

try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info("https://www.youtube.com/watch?v=dQw4w9WgXcQ", download=False)
        print(f"SUCCESS: '{info.get('title', 'Unknown')}'")
        print(f"Duration: {info.get('duration')} seconds")
except Exception as e:
    print(f"FAILED: {e}")
