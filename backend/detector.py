"""
Detect media source type from URL.
"""

import httpx


def detect_source(url: str) -> str:
    """
    Detect the source type from a URL.
    
    Args:
        url: The media URL to analyze
        
    Returns:
        One of: "youtube" | "spotify" | "soundcloud" | "podcast"
        
    Raises:
        ValueError: If the URL is not supported
    """
    url_lower = url.lower()
    
    # YouTube
    if "youtube.com" in url_lower or "youtu.be" in url_lower:
        return "youtube"
    
    # Spotify
    if "spotify.com" in url_lower or "spotify.link" in url_lower or "spoti.fi" in url_lower:
        return "spotify"
    
    # SoundCloud
    if "soundcloud.com" in url_lower:
        return "soundcloud"
    
    # Podcast RSS feed - check URL patterns
    if url_lower.endswith(".xml") or url_lower.endswith(".rss"):
        return "podcast"
    
    if "/feed" in url_lower or "/rss" in url_lower:
        return "podcast"
    
    # Last resort: make a HEAD request to check Content-Type
    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.head(url, follow_redirects=True)
            content_type = response.headers.get("content-type", "").lower()
            
            if "application/rss+xml" in content_type or "application/xml" in content_type:
                return "podcast"
    except Exception:
        # If HEAD request fails, we can't determine it's a podcast
        pass
    
    raise ValueError(f"Unsupported URL: {url}")


def is_playlist_url(url: str, source: str) -> bool:
    """
    Detect if URL points to a playlist/album/feed vs single item.
    
    Args:
        url: The media URL
        source: The detected source type
        
    Returns:
        True if the URL represents a collection of items
    """
    url_lower = url.lower()
    
    if source == "youtube":
        return "playlist" in url_lower or "list=" in url_lower
    
    elif source == "spotify":
        return "/playlist/" in url_lower or "/album/" in url_lower
    
    elif source == "soundcloud":
        return "/sets/" in url_lower
    
    elif source == "podcast":
        # RSS feeds are always collections
        return True
    
    return False
