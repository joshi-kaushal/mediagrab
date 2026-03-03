#!/usr/bin/env python3
"""
Test script to verify MediaGrab backend with cookies.
This simulates what the frontend will do.
"""

import requests
import time
import json

BASE_URL = "http://localhost:8000"

def test_youtube_download():
    """Test downloading a YouTube video with cookies."""
    
    # Test URL - replace with any video you want
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    
    print(f"\n🎵 Testing MediaGrab Backend\n")
    print(f"URL: {test_url}\n")
    
    # Step 1: Get media info
    print("📋 Step 1: Fetching media info...")
    try:
        response = requests.get(f"{BASE_URL}/api/info", params={"url": test_url}, timeout=10)
        response.raise_for_status()
        info = response.json()
        print(f"✓ Found: {info['title']}")
        print(f"  Source: {info['source']}")
        print(f"  Duration: {info.get('duration', 'N/A')}")
        print(f"  Playlist: {info['is_playlist']}\n")
    except Exception as e:
        print(f"✗ Failed: {e}\n")
        return
    
    # Step 2: Start download
    print("⬇️  Step 2: Starting download...")
    try:
        download_request = {
            "url": test_url,
            "mode": "audio",
            "format": "mp3",
            "quality": "best"
        }
        response = requests.post(f"{BASE_URL}/api/download", json=download_request, timeout=10)
        response.raise_for_status()
        result = response.json()
        job_id = result["job_id"]
        print(f"✓ Job started: {job_id}\n")
    except Exception as e:
        print(f"✗ Failed: {e}\n")
        return
    
    # Step 3: Poll for progress
    print("⏳ Step 3: Watching progress...")
    while True:
        try:
            response = requests.get(f"{BASE_URL}/api/status/{job_id}", timeout=5)
            response.raise_for_status()
            status = response.json()
            
            if status["status"] == "error":
                print(f"\n✗ Download failed: {status['error']}")
                return
            
            if status["status"] == "done":
                print(f"\n✓ Download complete!")
                print(f"  Filename: {status['filename']}")
                break
            
            # Show progress
            progress = status["progress"]
            speed = status.get("speed", "")
            eta = status.get("eta", "")
            current = status.get("current_track", "")
            
            status_line = f"  {status['status'].capitalize()}: {progress:.1f}%"
            if speed:
                status_line += f" | {speed}"
            if eta:
                status_line += f" | ETA {eta}"
            if current:
                status_line += f" | {current}"
            
            print(status_line, end='\r')
            time.sleep(1)
            
        except Exception as e:
            print(f"\n✗ Error checking status: {e}")
            return
    
    # Step 4: Get download URL
    print(f"\n📥 Step 4: File ready for download")
    download_url = f"{BASE_URL}/api/file/{job_id}"
    print(f"  Download URL: {download_url}")
    print(f"\n  Open this URL in your browser to download the file.")
    print(f"  After downloading, the file will be automatically deleted from the server.\n")
    
    print("✅ Test completed successfully!\n")

if __name__ == "__main__":
    test_youtube_download()
