"""
Detect media source type and capabilities from any HTTP/HTTPS URL.
"""

import asyncio
import ipaddress
import socket
from urllib.parse import urlparse

import httpx


SOURCE_LABELS: dict[str, str] = {
    "youtube": "YouTube",
    "spotify": "Spotify",
    "soundcloud": "SoundCloud",
    "podcast": "Podcast RSS",
    "instagram": "Instagram",
    "twitter": "X (Twitter)",
    "reddit": "Reddit",
    "tiktok": "TikTok",
    "twitch": "Twitch",
    "vimeo": "Vimeo",
    "facebook": "Facebook",
    "linkedin": "LinkedIn",
    "bandcamp": "Bandcamp",
    "imgur": "Imgur",
    "pinterest": "Pinterest",
    "wikimediacommons": "Wikimedia Commons",
    "article": "Web Article",
    "direct": "Direct Media",
    "generic": "Web Media",
}

AUDIO_ONLY_EXTRACTORS = {
    "soundcloud",
    "bandcamp",
    "mixcloud",
    "spotify",
    "podcast",
}

BLOCKED_HOST_SUFFIXES = (".local", ".internal", ".localhost")
RSS_CONTENT_TYPES = (
    "application/rss+xml",
    "application/atom+xml",
    "application/xml",
    "text/xml",
)


def _is_disallowed_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_url(url: str) -> str:
    """Validate HTTP/HTTPS scheme and reject obvious local/private hosts."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid URL: {url}")

    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host or host == "localhost" or host.endswith(BLOCKED_HOST_SUFFIXES):
        raise ValueError("Local or private network URLs are not allowed.")

    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        return cleaned

    if _is_disallowed_ip(ip_obj):
        raise ValueError("Private or loopback IP URLs are not allowed.")

    return cleaned


async def ensure_public_host(url: str) -> None:
    """Resolve hostname off the event loop and reject private/loopback/link-local IPs."""
    host = (urlparse(url).hostname or "").strip()
    if not host:
        raise ValueError(f"Invalid URL: {url}")

    try:
        infos = await asyncio.to_thread(
            socket.getaddrinfo, host, None, type=socket.SOCK_STREAM
        )
    except socket.gaierror:
        return

    for info in infos:
        addr = info[4][0]
        try:
            ip_obj = ipaddress.ip_address(addr.split("%")[0])
        except ValueError:
            continue
        if _is_disallowed_ip(ip_obj):
            raise ValueError("Private or loopback network targets are not allowed.")


async def is_rss_feed_url(url: str) -> bool:
    """Non-blocking HEAD check to detect RSS/Atom podcast feeds without XML URL extensions."""
    try:
        async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
            response = await client.head(url)
            content_type = response.headers.get("content-type", "").lower()
            return any(ct in content_type for ct in RSS_CONTENT_TYPES)
    except Exception:
        return False


def normalize_extractor_source(raw: str | None) -> str:
    """Map yt-dlp or gallery-dl extractor names into clean UI source slugs."""
    if not raw:
        return "generic"
    key = raw.lower().split(":")[0].strip()
    if key.startswith("youtube"):
        return "youtube"
    if key.startswith("soundcloud"):
        return "soundcloud"
    if key.startswith("twitter") or key == "x":
        return "twitter"
    if key.startswith("instagram"):
        return "instagram"
    if key.startswith("reddit"):
        return "reddit"
    if key.startswith("tiktok"):
        return "tiktok"
    if key.startswith("twitch"):
        return "twitch"
    if key.startswith("vimeo"):
        return "vimeo"
    if key.startswith("facebook"):
        return "facebook"
    if key.startswith("bandcamp"):
        return "bandcamp"
    if key.startswith("imgur"):
        return "imgur"
    if key.startswith("pinterest"):
        return "pinterest"
    if key.startswith("wikimedia"):
        return "wikimediacommons"
    return key


def format_source_label(source: str, fallback: str | None = None) -> str:
    if source in SOURCE_LABELS:
        return SOURCE_LABELS[source]
    if fallback:
        return fallback
    return source.replace("_", " ").title()


def detect_source(url: str) -> str:
    """
    Pure, non-blocking source routing category from a URL.

    Returns one of:
      "spotify" | "podcast" | "youtube" | "soundcloud" | "universal"
    """
    cleaned = validate_url(url)
    url_lower = cleaned.lower()
    path_lower = urlparse(cleaned).path.lower()

    if "youtube.com" in url_lower or "youtu.be" in url_lower:
        return "youtube"

    if "spotify.com" in url_lower or "spotify.link" in url_lower or "spoti.fi" in url_lower:
        return "spotify"

    if "soundcloud.com" in url_lower:
        return "soundcloud"

    if path_lower.endswith((".xml", ".rss")) or "/feed" in path_lower or "/rss" in path_lower:
        return "podcast"

    return "universal"


def is_playlist_url(url: str, source: str) -> bool:
    """Detect if URL likely points to a playlist/album/collection vs single item."""
    url_lower = url.lower()

    if source == "youtube":
        return "playlist" in url_lower or "list=" in url_lower

    if source == "spotify":
        return "/playlist/" in url_lower or "/album/" in url_lower

    if source == "soundcloud":
        return "/sets/" in url_lower

    if source == "podcast":
        return True

    return False
