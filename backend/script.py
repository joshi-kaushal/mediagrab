#!/usr/bin/env python3
"""
YouTube Downloader
------------------
Uses yt-dlp's Python API directly (no subprocess for downloading).
ffmpeg is still required for audio conversion and stream merging.

Install dependencies:
    pip install yt-dlp rich questionary

ffmpeg on Windows:
    winget install ffmpeg
    -- or download from https://www.gyan.dev/ffmpeg/builds/
"""

import sys
import shutil
import os
from pathlib import Path
import argparse

# ── Dependency check (with helpful install message) ───────────────────────────

def check_deps():
    missing = []
    try:
        import yt_dlp  # noqa
    except ImportError:
        missing.append("yt-dlp   →  pip install yt-dlp")
    try:
        import questionary  # noqa
    except ImportError:
        missing.append("questionary  →  pip install questionary")
    try:
        import rich  # noqa
    except ImportError:
        missing.append("rich  →  pip install rich")

    if missing:
        print("\n❌  Missing Python packages. Run:\n")
        for m in missing:
            print(f"    pip install {m.split()[0]}")
        sys.exit(1)

    # ffmpeg must be on PATH
    if not shutil.which("ffmpeg"):
        print("\n❌  ffmpeg not found on PATH.")
        print("    Windows:  winget install ffmpeg")
        print("    Mac:      brew install ffmpeg")
        print("    Linux:    sudo apt install ffmpeg\n")
        sys.exit(1)

check_deps()

# ── Imports (after dep check) ─────────────────────────────────────────────────

import yt_dlp
import questionary
from rich.console import Console
from rich.progress import (
    Progress, BarColumn, TextColumn,
    DownloadColumn, TransferSpeedColumn, TimeRemainingColumn
)
from rich.text import Text
from rich import print as rprint

console = Console()

# ── Progress hook using rich ──────────────────────────────────────────────────

class RichProgress:
    """Plugs into yt-dlp's progress_hooks."""

    def __init__(self):
        self.progress = Progress(
            TextColumn("[cyan]{task.description}"),
            BarColumn(bar_width=30),
            "[progress.percentage]{task.percentage:>5.1f}%",
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console=console,
            transient=False,
        )
        self._task = None
        self._started = False
        self._current_file = ""

    def __call__(self, d):
        status = d.get("status")

        if status == "downloading":
            filename = Path(d.get("filename", "")).name
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)

            if not self._started:
                self.progress.start()
                self._started = True

            if filename != self._current_file:
                if self._task is not None:
                    self.progress.remove_task(self._task)
                short = filename if len(filename) <= 55 else "…" + filename[-52:]
                self._task = self.progress.add_task(short, total=max(total, 1))
                self._current_file = filename

            if self._task is not None and total:
                self.progress.update(self._task, completed=downloaded, total=total)

        elif status == "finished":
            if self._task is not None and isinstance(self._task, int) and 0 <= self._task < len(self.progress.tasks):
                self.progress.update(self._task, completed=self.progress.tasks[self._task].total)
            console.print(f"  [green]✓[/green] [dim]{Path(d.get('filename','')).name}[/dim]")

        elif status == "error":
            console.print(f"  [red]✗ Error downloading {d.get('filename','')}[/red]")

    def stop(self):
        if self._started:
            self.progress.stop()

# ── Fetch info ────────────────────────────────────────────────────────────────

def fetch_info(url: str) -> list[dict]:
    """Returns a list of entries (1 for video, N for playlist)."""
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,   # fast — don't download, just list
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    if "entries" in info:
        # Playlist
        entries = list(info["entries"])
        playlist_title = info.get("title", "Playlist")
        for e in entries:
            e["_playlist_title"] = playlist_title
        return entries, playlist_title
    else:
        return [info], None

# ── Build yt-dlp options ──────────────────────────────────────────────────────

def build_ydl_opts(mode: str, audio_fmt: str, video_quality: str,
                   output_dir: Path, progress_hook, is_single_song: bool = False,
                   custom_title: str = None) -> dict:

    if custom_title:
        # Custom name for single song
        output_template = str(output_dir / f"{custom_title}.%(ext)s")
    else:
        # Use title (no playlist index)
        output_template = str(output_dir / "%(title)s.%(ext)s")

    common = {
        "outtmpl": output_template,
        "writethumbnail": False,       # yt-dlp embeds it directly
        "embedthumbnail": True,
        "addmetadata": True,
        "postprocessors": [],
        "progress_hooks": [progress_hook],
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,            # we handle progress ourselves
    }

    if mode == "audio":
        common["format"] = "bestaudio/best"
        common["postprocessors"] = [
            {   # convert to chosen format
                "key": "FFmpegExtractAudio",
                "preferredcodec": audio_fmt,
                "preferredquality": "0",   # VBR best
            },
            {   # embed metadata
                "key": "FFmpegMetadata",
                "add_metadata": True,
            },
            {   # embed thumbnail
                "key": "EmbedThumbnail",
            },
        ]
    else:
        # Video: prefer h264+aac in mp4 for Windows compatibility
        if video_quality == "best":
            fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"
        else:
            fmt = (
                f"bestvideo[ext=mp4][height<={video_quality}]+bestaudio[ext=m4a]"
                f"/bestvideo[height<={video_quality}]+bestaudio"
                f"/best[height<={video_quality}]"
            )
        common["format"] = fmt
        common["merge_output_format"] = "mp4"
        common["postprocessors"] = [
            {"key": "FFmpegMetadata", "add_metadata": True},
        ]

    return common

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="YouTube Downloader")
    parser.add_argument("--url", type=str, help="YouTube URL (video or playlist)")
    args = parser.parse_args()

    console.print("\n[bold yellow]🎵  YouTube Downloader[/bold yellow]\n")

    # 1. URL
    if args.url:
        url = args.url
    else:
        url = questionary.text(
            "YouTube URL (video or playlist):",
            validate=lambda v: True if ("youtube.com" in v or "youtu.be" in v)
                               else "Please enter a valid YouTube URL"
        ).ask()
   
    if not url:
        sys.exit(0)

    # 2. Fetch info
    with console.status("[cyan]Fetching info from YouTube...[/cyan]"):
        try:
            entries, playlist_title = fetch_info(url)
        except Exception as e:
            console.print(f"[red]Failed to fetch URL:[/red] {e}")
            sys.exit(1)

    is_playlist = len(entries) > 1
    if is_playlist:
        console.print(f'[green]Playlist:[/green] [bold]"{playlist_title}"[/bold] — {len(entries)} tracks\n')
    else:
        console.print(f'[green]Found:[/green] [bold]{entries[0].get("title", "Unknown")}[/bold]\n')

    # 3. Mode
    mode = questionary.select(
        "Download as:",
        choices=[
            questionary.Choice("🎵  Audio only", value="audio"),
            questionary.Choice("🎬  Video + Audio (MP4)", value="video"),
        ]
    ).ask()
    if not mode:
        sys.exit(0)

    # 4. Rename (single songs only)
    custom_title = None
    if not is_playlist:
        rename = questionary.confirm("Rename the file?", default=False).ask()
        if rename:
            custom_title = questionary.text("Enter new filename (without extension):").ask()

    # 5. Format / quality
    audio_fmt = "mp3"
    video_quality = "1080"

    if mode == "audio":
        audio_fmt = questionary.select(
            "Audio format:",
            choices=[
                questionary.Choice("MP3   — universal, smaller files  [default]", value="mp3"),
                questionary.Choice("FLAC  — lossless, larger files", value="flac"),
                questionary.Choice("M4A   — AAC, great for Apple devices", value="m4a"),
                questionary.Choice("OGG   — open format", value="ogg"),
            ],
            default="mp3"
        ).ask() or "mp3"
    else:
        video_quality = questionary.select(
            "Max video quality:",
            choices=[
                questionary.Choice("1080p  [default]", value="1080"),
                questionary.Choice("Best available (4K if present)", value="best"),
                questionary.Choice("720p", value="720"),
                questionary.Choice("480p", value="480"),
            ],
            default="1080"
        ).ask() or "1080"

    # 6. Output folder
    default_out = str(Path.home() / "Downloads" / "YouTube")
    out_str = questionary.text("Output folder:", default=default_out).ask()
    if not out_str:
        sys.exit(0)
    output_dir = Path(out_str)

    if is_playlist:
        create_sub = questionary.confirm(
            f'Create subfolder "{playlist_title}"?', default=True
        ).ask()
        if create_sub and playlist_title:
            # Sanitize folder name
            safe = "".join(c for c in playlist_title if c not in r'<>:"/\|?*').strip()
            output_dir = output_dir / safe

    output_dir.mkdir(parents=True, exist_ok=True)

    # 7. Summary
    fmt_label = audio_fmt.upper() if mode == "audio" else f"MP4 {'best' if video_quality == 'best' else video_quality + 'p'}"
    console.print(
        f"\n  [bold]`What:[/bold]   {'%d tracks from "%s"' % (len(entries), playlist_title) if is_playlist else entries[0].get('title','')}\n"
        f"  [bold]Format:[/bold] [magenta]{fmt_label}[/magenta]\n"
        f"  [bold]Extras:[/bold] [green]thumbnail ✓  metadata ✓  progress bar ✓[/green]\n"
        f"  [bold]To:[/bold]     [underline]{output_dir}[/underline]\n"
    )

    if not questionary.confirm("Start download?", default=True).ask():
        console.print("[yellow]Cancelled.[/yellow]")
        sys.exit(0)

    # 8. Download
    console.print()
    progress_hook = RichProgress()
    ydl_opts = build_ydl_opts(mode, audio_fmt, video_quality, output_dir, progress_hook,
                              is_single_song=not is_playlist, custom_title=custom_title)

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except yt_dlp.utils.DownloadError as e:
        console.print(f"[red]Download error:[/red] {e}")
        sys.exit(1)
    finally:
        progress_hook.stop()

    console.print(f"\n[bold green]✅  All done![/bold green] [dim]Files saved to: {output_dir}[/dim]\n")


if __name__ == "__main__":
    main()
