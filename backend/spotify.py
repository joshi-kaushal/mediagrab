"""
Spotify metadata extraction and YouTube Music matching without spotdl.
"""

import asyncio
import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

SPOTIFY_URL_RE = re.compile(
    r"open\.spotify\.com/(?:intl-[a-z-]+/)?(track|album|playlist)/([A-Za-z0-9]+)"
)
NEXT_DATA_RE = re.compile(
    r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL
)
SHORT_LINK_HOSTS = ("spotify.link", "spoti.fi")


@dataclass
class SpotifyTrack:
    title: str
    artist: str
    duration_ms: int | None = None

    @property
    def display_name(self) -> str:
        return f"{self.artist} - {self.title}" if self.artist else self.title


@dataclass
class SpotifyCollection:
    kind: str  # "track" | "album" | "playlist"
    title: str
    thumbnail: str | None
    uploader: str | None
    tracks: list[SpotifyTrack]

    @property
    def is_playlist(self) -> bool:
        return self.kind in ("album", "playlist") or len(self.tracks) > 1


async def _resolve_spotify_url(client: httpx.AsyncClient, url: str) -> tuple[str, str]:
    """Extract (kind, spotify_id) from a Spotify URL, resolving short links if needed."""
    match = SPOTIFY_URL_RE.search(url)
    if match:
        return match.group(1), match.group(2)

    if any(host in url.lower() for host in SHORT_LINK_HOSTS):
        resp = await client.get(url)
        match = SPOTIFY_URL_RE.search(str(resp.url))
        if match:
            return match.group(1), match.group(2)

    raise ValueError("Invalid Spotify URL. Expected a track, album, or playlist link.")


def _extract_thumbnail(entity: dict[str, Any], oembed: dict[str, Any]) -> str | None:
    if isinstance(oembed.get("thumbnail_url"), str):
        return oembed["thumbnail_url"]

    cover_sources = entity.get("coverArt", {}).get("sources") or []
    if cover_sources and isinstance(cover_sources[0], dict):
        return cover_sources[0].get("url")

    visual_images = entity.get("visualIdentity", {}).get("image") or []
    if visual_images and isinstance(visual_images[0], dict):
        return visual_images[0].get("url")

    return None


async def fetch_spotify_collection(url: str) -> SpotifyCollection:
    """
    Fetch Spotify track, album, or playlist metadata via public embed & oEmbed endpoints.
    """
    headers = {"User-Agent": "Mozilla/5.0"}
    async with httpx.AsyncClient(
        timeout=10.0, follow_redirects=True, headers=headers
    ) as client:
        kind, spotify_id = await _resolve_spotify_url(client, url)
        canonical_url = f"https://open.spotify.com/{kind}/{spotify_id}"
        embed_url = f"https://open.spotify.com/embed/{kind}/{spotify_id}"
        oembed_url = f"https://open.spotify.com/oembed?url={canonical_url}"

        embed_resp, oembed_resp = await asyncio.gather(
            client.get(embed_url),
            client.get(oembed_url),
            return_exceptions=True,
        )

    if isinstance(embed_resp, Exception):
        raise RuntimeError(f"Failed to reach Spotify: {embed_resp}")
    if embed_resp.status_code == 404:
        raise ValueError("Spotify item not found or private.")
    embed_resp.raise_for_status()

    match = NEXT_DATA_RE.search(embed_resp.text)
    if not match:
        raise RuntimeError("Could not parse Spotify metadata.")

    next_data = json.loads(match.group(1))
    entity = (
        next_data.get("props", {})
        .get("pageProps", {})
        .get("state", {})
        .get("data", {})
        .get("entity", {})
    )
    if not entity:
        raise ValueError("No tracks found for this Spotify URL.")

    oembed: dict[str, Any] = {}
    if not isinstance(oembed_resp, Exception) and oembed_resp.status_code == 200:
        try:
            oembed = oembed_resp.json()
        except Exception:
            oembed = {}

    thumbnail = _extract_thumbnail(entity, oembed)

    if kind == "track":
        title = entity.get("title") or entity.get("name") or oembed.get("title") or "Unknown Track"
        artists = ", ".join(
            a.get("name", "").strip()
            for a in entity.get("artists", [])
            if isinstance(a, dict) and a.get("name")
        )
        return SpotifyCollection(
            kind="track",
            title=title,
            thumbnail=thumbnail,
            uploader=artists or None,
            tracks=[
                SpotifyTrack(
                    title=title,
                    artist=artists,
                    duration_ms=entity.get("duration"),
                )
            ],
        )

    collection_title = (
        entity.get("name")
        or entity.get("title")
        or oembed.get("title")
        or f"Spotify {kind.capitalize()}"
    )
    uploader = (entity.get("subtitle") or "").replace("\xa0", " ").strip() or None
    if not uploader:
        authors = entity.get("authors") or []
        if authors and isinstance(authors[0], dict):
            uploader = authors[0].get("name")

    tracks: list[SpotifyTrack] = []
    for item in entity.get("trackList", []):
        if not isinstance(item, dict):
            continue
        t_title = (item.get("title") or "").strip()
        if not t_title:
            continue
        t_artist = (item.get("subtitle") or "").replace("\xa0", " ").strip()
        tracks.append(
            SpotifyTrack(
                title=t_title,
                artist=t_artist,
                duration_ms=item.get("duration"),
            )
        )

    if not tracks:
        raise ValueError("No tracks found in this Spotify collection.")

    return SpotifyCollection(
        kind=kind,
        title=collection_title,
        thumbnail=thumbnail,
        uploader=uploader,
        tracks=tracks,
    )


def find_youtube_match(track: SpotifyTrack) -> str:
    """
    Search YouTube Music for the closest matching song URL, falling back to ytsearch1.
    """
    query = f"{track.artist} {track.title}".strip() if track.artist else track.title
    try:
        from ytmusicapi import YTMusic

        ytm = YTMusic()
        results = ytm.search(query, filter="songs", limit=3)
        if not results:
            results = ytm.search(query, filter="videos", limit=3)
        for item in results:
            video_id = item.get("videoId")
            if video_id:
                return f"https://www.youtube.com/watch?v={video_id}"
    except Exception:
        pass

    return f"ytsearch1:{query} audio"
