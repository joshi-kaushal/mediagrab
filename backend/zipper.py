"""
Streaming ZIP file generator.
"""

import io
import shutil
import zipfile
from pathlib import Path
from typing import Generator


def _cleanup_files(file_paths: list[Path]) -> None:
    """Delete downloaded source files and their parent job directory."""
    if not file_paths:
        return

    parent_dir = file_paths[0].parent
    for file_path in file_paths:
        try:
            if file_path.exists():
                file_path.unlink()
        except Exception as e:
            print(f"Error deleting {file_path}: {e}")

    try:
        if parent_dir.exists():
            shutil.rmtree(parent_dir)
    except Exception as e:
        print(f"Error deleting directory {parent_dir}: {e}")


def _stream_zip_stdlib(file_paths: list[Path]) -> Generator[bytes, None, None]:
    """Fallback ZIP streamer using stdlib zipfile when zipstream-ng is unavailable."""
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
        for file_path in file_paths:
            if file_path.exists() and file_path.is_file():
                zipf.write(file_path, file_path.name)
                buffer.seek(0)
                data = buffer.read()
                if data:
                    yield data
                    buffer.seek(0)
                    buffer.truncate()

    buffer.seek(0)
    remaining = buffer.read()
    if remaining:
        yield remaining

    _cleanup_files(file_paths)


def stream_zip(file_paths: list[Path], zip_filename: str) -> Generator[bytes, None, None]:
    """
    Generator that yields ZIP bytes in chunks using zipstream-ng, avoiding
    buffering entire tracks in memory. Deletes source files after streaming.
    """
    try:
        import zipstream
    except ImportError:
        yield from _stream_zip_stdlib(file_paths)
        return

    zs = zipstream.ZipStream()
    for file_path in file_paths:
        if file_path.exists() and file_path.is_file():
            zs.add_path(file_path, file_path.name)

    yield from zs
    _cleanup_files(file_paths)
