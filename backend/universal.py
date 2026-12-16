"""
Universal link grabber handlers:
- Image galleries / carousels via gallery-dl
- Direct files / images / PDFs / media via httpx
- Web articles & blog posts via trafilatura (Markdown, HTML, TXT)
"""

import asyncio
import html as html_lib
import json
import mimetypes
import re
from pathlib import Path
from typing import Any, Awaitable, Callable, Literal
from urllib.parse import unquote, urlparse

import httpx

from detector import RSS_CONTENT_TYPES, format_source_label, normalize_extractor_source
from models import MediaInfo

ProgressCallback = Callable[[float, str, str, str], Awaitable[None]]

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}


class AuthWallError(Exception):
    """Raised when an external site blocks access behind login or anti-bot checks."""


AUTH_MESSAGE_PATTERNS = (
    "login required",
    "logged-in",
    "log in",
    "sign in",
    "cookies",
    "not granting access",
    "empty media response",
    "prove you're a human",
    "blocked by network security",
    "http error 401",
    "http error 403",
    "http error 429",
    "401 unauthorized",
    "403 forbidden",
    "429 too many requests",
    "too many requests",
    "rate limit",
    "rate-limit",
    "captcha",
    "security challenge",
    "human challenge",
    "authrequired",
    "authentication",
    "redirected to login",
    "private profile",
    "private account",
)

AUTH_BODY_PATTERNS = (
    "prove you're a human",
    "blocked by network security",
    "log in to instagram",
    "sign in to confirm",
    "please wait a few minutes before you try again",
    "enable javascript and cookies to continue",
    "verify you are human",
)


def _platform_name_from_url(url: str) -> str:
    lower = url.lower()
    if "instagram.com" in lower:
        return "Instagram"
    if "reddit.com" in lower or "redd.it" in lower:
        return "Reddit"
    if "twitter.com" in lower or "x.com/" in lower:
        return "X (Twitter)"
    if "youtube.com" in lower or "youtu.be" in lower:
        return "YouTube"
    if "tiktok.com" in lower:
        return "TikTok"
    if "facebook.com" in lower or "fb.watch" in lower:
        return "Facebook"
    if "linkedin.com" in lower:
        return "LinkedIn"
    return urlparse(url).netloc or "This site"


def detect_auth_wall(
    url: str,
    message: str | None = None,
    status_code: int | None = None,
    body: str | None = None,
) -> str | None:
    """
    Detect login walls, 401/403/429 blocks, or human-verification challenges and
    return a clear user-facing error message if detected.
    """
    is_blocked = status_code in (401, 403, 429)

    if not is_blocked and message:
        msg_lower = message.lower()
        is_blocked = any(p in msg_lower for p in AUTH_MESSAGE_PATTERNS)

    if not is_blocked and body:
        body_lower = body[:25000].lower()
        is_blocked = any(p in body_lower for p in AUTH_BODY_PATTERNS)

    if not is_blocked:
        return None

    platform = _platform_name_from_url(url)
    return (
        f"{platform} requires login or anti-bot verification for this link, "
        "so it cannot be downloaded right now — we are working on this."
    )


def sanitize_filename(name: str, fallback: str = "download", max_len: int = 120) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return (cleaned[:max_len].rstrip(" .")) or fallback


def _filename_from_response(url: str, headers: httpx.Headers, content_type: str) -> str:
    cd = headers.get("content-disposition", "")
    match = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";\r\n]+)"?', cd, re.IGNORECASE)
    if match:
        return sanitize_filename(unquote(match.group(1).strip()))

    path_name = unquote(Path(urlparse(url).path).name)
    if path_name and "." in path_name:
        stem, ext = path_name.rsplit(".", 1)
        return f"{sanitize_filename(stem)}.{sanitize_filename(ext, 'bin', 12)}"

    mime = content_type.split(";")[0].strip().lower()
    ext = mimetypes.guess_extension(mime) or ".bin"
    base = sanitize_filename(path_name or urlparse(url).netloc or "file")
    return f"{base}{ext}"


async def probe_direct_media(url: str) -> MediaInfo | Literal["podcast"] | None:
    """
    Probe URL via HEAD to see if it points to an RSS feed, image, audio, video, or document.
    Returns "podcast", a MediaInfo, or None.
    """
    try:
        async with httpx.AsyncClient(
            timeout=6.0, follow_redirects=True, headers=BROWSER_HEADERS
        ) as client:
            resp = await client.head(url)
            auth_msg = detect_auth_wall(url, status_code=resp.status_code)
            if auth_msg:
                raise AuthWallError(auth_msg)
            if resp.status_code >= 400:
                return None
            content_type = resp.headers.get("content-type", "").split(";")[0].strip().lower()
            if not content_type or "text/html" in content_type or "application/xhtml" in content_type:
                return None

            if any(ct in content_type for ct in RSS_CONTENT_TYPES):
                return "podcast"

            filename = _filename_from_response(str(resp.url), resp.headers, content_type)
            host = urlparse(str(resp.url)).netloc

            if content_type.startswith("image/"):
                return MediaInfo(
                    title=filename,
                    thumbnail=str(resp.url),
                    source="direct",
                    source_label="Direct Image",
                    media_kind="gallery",
                    available_modes=["gallery"],
                    is_playlist=False,
                    uploader=host,
                )
            if content_type.startswith("audio/"):
                return MediaInfo(
                    title=filename,
                    source="direct",
                    source_label="Direct Audio",
                    media_kind="audio",
                    available_modes=["audio"],
                    is_playlist=False,
                    uploader=host,
                )
            if content_type.startswith("video/"):
                return MediaInfo(
                    title=filename,
                    source="direct",
                    source_label="Direct Video",
                    media_kind="video",
                    available_modes=["audio", "video"],
                    is_playlist=False,
                    uploader=host,
                )
            if content_type in (
                "application/pdf",
                "application/epub+zip",
                "application/zip",
                "application/octet-stream",
            ):
                return MediaInfo(
                    title=filename,
                    source="direct",
                    source_label="Direct File",
                    media_kind="file",
                    available_modes=["file"],
                    is_playlist=False,
                    uploader=host,
                )
    except AuthWallError:
        raise
    except Exception:
        return None
    return None


async def download_direct_file(
    url: str,
    output_dir: Path,
    progress_callback: ProgressCallback,
) -> list[Path]:
    """Stream any direct file/image/PDF URL into output_dir."""
    async with httpx.AsyncClient(
        timeout=300.0, follow_redirects=True, headers=BROWSER_HEADERS
    ) as client:
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            filename = _filename_from_response(str(response.url), response.headers, content_type)
            output_path = output_dir / filename
            total_size = int(response.headers.get("content-length", 0))
            downloaded = 0

            with open(output_path, "wb") as f:
                async for chunk in response.aiter_bytes(chunk_size=16384):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        pct = min((downloaded / total_size) * 100.0, 100.0)
                        speed = f"{downloaded / 1024 / 1024:.1f} MB"
                        await progress_callback(pct, speed, "", filename)

    await progress_callback(100.0, "", "", filename)
    return [output_path]


async def fetch_gallery_info(url: str) -> MediaInfo | None:
    """
    Use gallery-dl to check if url is a supported image/media gallery or post.
    Returns MediaInfo if gallery-dl extracts >= 1 item, else None.
    """
    try:
        from gallery_dl import extractor as gdl_extractor
    except ImportError:
        return None

    if gdl_extractor.find(url) is None:
        return None

    proc = await asyncio.create_subprocess_exec(
        "gallery-dl",
        "-j",
        "--no-input",
        "--range",
        "1-100",
        url,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=15.0)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        return None

    err_text = stderr.decode("utf-8", errors="ignore").strip() if stderr else ""
    if proc.returncode != 0 or not stdout:
        auth_msg = detect_auth_wall(url, message=err_text)
        if auth_msg:
            raise AuthWallError(auth_msg)
        return None

    try:
        entries = json.loads(stdout.decode("utf-8", errors="ignore"))
    except json.JSONDecodeError:
        return None

    dir_meta: dict[str, Any] = {}
    items: list[tuple[str, dict[str, Any]]] = []
    gdl_errors: list[str] = []
    for entry in entries:
        if not isinstance(entry, list) or len(entry) < 2:
            continue
        if entry[0] == -1 and isinstance(entry[1], dict):
            msg = entry[1].get("message") or entry[1].get("error")
            if msg:
                gdl_errors.append(str(msg))
        elif entry[0] == 2 and isinstance(entry[1], dict):
            dir_meta = entry[1]
        elif entry[0] == 3 and isinstance(entry[1], str):
            item_meta = entry[2] if len(entry) > 2 and isinstance(entry[2], dict) else {}
            items.append((entry[1], item_meta))

    if not items:
        combined_err = " | ".join(p for p in [err_text, *gdl_errors] if p)
        auth_msg = detect_auth_wall(url, message=combined_err)
        if auth_msg:
            raise AuthWallError(auth_msg)
        return None

    first_url, first_meta = items[0]
    category = first_meta.get("category") or dir_meta.get("category") or "gallery"
    source = normalize_extractor_source(category)
    title = (
        dir_meta.get("title")
        or first_meta.get("title")
        or first_meta.get("description")
        or dir_meta.get("description")
        or first_meta.get("filename")
        or f"{format_source_label(source)} Gallery"
    )
    if isinstance(title, str) and len(title) > 140:
        title = title[:137] + "..."

    uploader = (
        dir_meta.get("author")
        or dir_meta.get("username")
        or first_meta.get("author")
        or first_meta.get("username")
    )
    if isinstance(uploader, dict):
        uploader = uploader.get("name") or uploader.get("nick")

    first_ext = str(first_meta.get("extension", "")).lower()
    thumb = first_url if first_ext in ("jpg", "jpeg", "png", "webp", "gif", "svg") else None

    return MediaInfo(
        title=str(title),
        thumbnail=thumb,
        source=source,
        source_label=format_source_label(source),
        media_kind="gallery",
        available_modes=["gallery"],
        is_playlist=len(items) > 1,
        track_count=len(items),
        uploader=str(uploader) if uploader else None,
    )


async def download_gallery(
    url: str,
    output_dir: Path,
    progress_callback: ProgressCallback,
) -> list[Path]:
    """Download all gallery items into output_dir using gallery-dl."""
    await progress_callback(5.0, "", "", "Fetching gallery items...")

    proc = await asyncio.create_subprocess_exec(
        "gallery-dl",
        "--no-input",
        "--no-part",
        "--windows-filenames",
        "--retries",
        "0",
        "--range",
        "1-50",
        "-D",
        str(output_dir),
        url,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    async def _stream_and_wait() -> tuple[int, bytes]:
        count = 0
        if proc.stdout is not None:
            async for raw_line in proc.stdout:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if line:
                    count += 1
                    pct = min(10.0 + count * 4.0, 95.0)
                    await progress_callback(pct, "", "", Path(line).name)
        _, err = await proc.communicate()
        return proc.returncode or 0, err

    try:
        rc, stderr = await asyncio.wait_for(_stream_and_wait(), timeout=90.0)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        rc, stderr = 1, b"Gallery download timed out"

    files = sorted(p for p in output_dir.rglob("*") if p.is_file())
    if rc != 0 and not files:
        err_text = stderr.decode("utf-8", errors="ignore").strip()
        auth_msg = detect_auth_wall(url, message=err_text)
        raise RuntimeError(auth_msg or err_text or "gallery-dl could not download this URL")

    await progress_callback(100.0, "", "", "")
    return files


async def fetch_article_info(url: str) -> MediaInfo | None:
    """
    Fetch an HTML webpage and inspect readable article content using trafilatura.
    """
    try:
        import trafilatura
    except ImportError:
        return None

    try:
        async with httpx.AsyncClient(
            timeout=12.0, follow_redirects=True, headers=BROWSER_HEADERS
        ) as client:
            resp = await client.get(url)
            raw_html = resp.text
            auth_msg = detect_auth_wall(url, status_code=resp.status_code, body=raw_html)
            if auth_msg:
                raise AuthWallError(auth_msg)
            if resp.status_code >= 400:
                return None
            content_type = resp.headers.get("content-type", "").lower()
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                return None
            final_url = str(resp.url)
    except AuthWallError:
        raise
    except Exception:
        return None

    def _extract() -> Any:
        return trafilatura.bare_extraction(
            raw_html,
            url=final_url,
            with_metadata=True,
            include_comments=False,
        )

    doc = await asyncio.to_thread(_extract)
    if doc is None:
        return None

    text = (getattr(doc, "text", None) or "").strip()
    if len(text) < 100:
        return None

    host = urlparse(final_url).netloc
    title = getattr(doc, "title", None) or host or "Web Article"
    author = getattr(doc, "author", None)
    sitename = getattr(doc, "sitename", None) or host
    description = getattr(doc, "description", None) or (
        text[:220] + "..." if len(text) > 220 else text
    )
    thumbnail = getattr(doc, "image", None)

    return MediaInfo(
        title=title,
        thumbnail=thumbnail,
        source="article",
        source_label="Web Article",
        media_kind="article",
        available_modes=["article"],
        is_playlist=False,
        uploader=author or sitename,
        description=description,
    )


async def download_article(
    url: str,
    fmt: str,
    output_dir: Path,
    progress_callback: ProgressCallback,
) -> list[Path]:
    """Extract readable article content from a webpage and save as .md, .html, or .txt."""
    import trafilatura

    await progress_callback(15.0, "", "", "Fetching webpage...")

    async with httpx.AsyncClient(
        timeout=15.0, follow_redirects=True, headers=BROWSER_HEADERS
    ) as client:
        resp = await client.get(url)
        raw_html = resp.text
        auth_msg = detect_auth_wall(url, status_code=resp.status_code, body=raw_html)
        if auth_msg:
            raise RuntimeError(auth_msg)
        resp.raise_for_status()
        final_url = str(resp.url)

    await progress_callback(55.0, "", "", "Extracting article...")

    def _build_article() -> tuple[str, str]:
        doc = trafilatura.bare_extraction(
            raw_html,
            url=final_url,
            with_metadata=True,
            include_comments=False,
        )
        title = (getattr(doc, "title", None) if doc else None) or urlparse(final_url).netloc or "article"
        author = getattr(doc, "author", None) if doc else None
        date = getattr(doc, "date", None) if doc else None

        if fmt == "html":
            body_html = trafilatura.extract(
                raw_html,
                url=final_url,
                output_format="html",
                include_links=True,
                include_images=True,
                include_formatting=True,
                with_metadata=False,
            )
            if not body_html:
                raise RuntimeError("Could not extract readable HTML from this page.")
            meta_line = " · ".join(p for p in [author, date, final_url] if p)
            content = (
                "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n"
                "<meta charset=\"utf-8\">\n"
                "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
                f"<title>{html_lib.escape(title)}</title>\n"
                "<style>body{font-family:system-ui,-apple-system,sans-serif;max-width:740px;"
                "margin:2.5rem auto;padding:0 1.25rem;line-height:1.7;color:#1e293b}"
                "h1{line-height:1.25;margin-bottom:.4rem}.meta{color:#64748b;font-size:.9rem;"
                "margin-bottom:2rem;word-break:break-all}img{max-width:100%;height:auto;border-radius:8px}"
                "pre,code{background:#f1f5f9;padding:.15em .35em;border-radius:4px}"
                "pre{padding:1rem;overflow-x:auto}blockquote{border-left:3px solid #0d9488;"
                "margin:1rem 0;padding-left:1rem;color:#475569}</style>\n</head>\n<body>\n"
                f"<h1>{html_lib.escape(title)}</h1>\n"
                f"<p class=\"meta\">{html_lib.escape(meta_line)}</p>\n"
                f"{body_html}\n</body>\n</html>\n"
            )
            return f"{sanitize_filename(title, 'article')}.html", content

        target_fmt = "markdown" if fmt == "md" else "txt"
        ext = "md" if fmt == "md" else "txt"
        extracted = trafilatura.extract(
            raw_html,
            url=final_url,
            output_format=target_fmt,
            include_links=True,
            include_images=(fmt == "md"),
            include_formatting=(fmt == "md"),
            with_metadata=True,
        )
        if not extracted:
            raise RuntimeError("Could not extract readable text from this page.")
        return f"{sanitize_filename(title, 'article')}.{ext}", extracted

    filename, content = await asyncio.to_thread(_build_article)
    out_path = output_dir / filename
    out_path.write_text(content, encoding="utf-8")

    await progress_callback(100.0, "", "", filename)
    return [out_path]
