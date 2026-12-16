#!/usr/bin/env python3
"""Quick test to see if yt-dlp works inside Docker without cookies or PO tokens."""
import yt_dlp

print("Testing YouTube access from Docker...")

ydl_opts = {
    "quiet": True,
    "no_warnings": True,
    "extract_flat": "in_playlist",
    "source_address": "0.0.0.0",
}

try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info("https://www.youtube.com/watch?v=dQw4w9WgXcQ", download=False)
        print(f"SUCCESS: '{info.get('title', 'Unknown')}'")
        print(f"Duration: {info.get('duration')} seconds")
except Exception as e:
    print(f"FAILED: {e}")
