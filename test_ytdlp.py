#!/usr/bin/env python3
"""Quick test to see if yt-dlp works inside Docker."""
import yt_dlp

print("Testing YouTube access from Docker...")

ydl_opts = {
    "quiet": True,
    "no_warnings": True,
    "extract_flat": True,
    "cookiefile": "cookies.txt",
    "extractor_args": {"youtube": {"player_client": ["android_creator", "android", "web"]}}
}

try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info("https://www.youtube.com/watch?v=0xyxtzD54rM", download=False)
        print(f"✅ SUCCESS: '{info.get('title', 'Unknown')}'")
        print(f"Duration: {info.get('duration')} seconds")
except Exception as e:
    print(f"❌ FAILED: {e}")
