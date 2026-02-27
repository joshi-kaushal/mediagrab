"""
Streaming ZIP file generator.
"""

import zipfile
import shutil
from pathlib import Path
from typing import Generator
import io


def stream_zip(file_paths: list[Path], zip_filename: str) -> Generator[bytes, None, None]:
    """
    Generator that yields ZIP bytes as they are written.
    Files are compressed and streamed immediately, allowing
    the client to start downloading before all files are processed.
    
    After all files are added to the ZIP, the source files and their
    parent directory are deleted.
    
    Args:
        file_paths: List of file paths to include in the ZIP
        zip_filename: Name for the ZIP file (not used in stream, just for reference)
        
    Yields:
        Bytes of the ZIP file as they are generated
    """
    # Use a BytesIO buffer for the ZIP
    buffer = io.BytesIO()
    
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in file_paths:
            if file_path.exists() and file_path.is_file():
                # Add file to ZIP with just its name (no directory structure)
                zipf.write(file_path, file_path.name)
                
                # Yield the current buffer contents
                buffer.seek(0)
                data = buffer.read()
                if data:
                    yield data
                    # Reset buffer for next file
                    buffer.seek(0)
                    buffer.truncate()
    
    # Finalize the ZIP (write central directory)
    buffer.seek(0)
    remaining = buffer.read()
    if remaining:
        yield remaining
    
    # Clean up: delete all source files and their parent directory
    try:
        # Get the parent directory (should be downloads/{job_id}/)
        if file_paths:
            parent_dir = file_paths[0].parent
            
            # Delete all files
            for file_path in file_paths:
                try:
                    if file_path.exists():
                        file_path.unlink()
                except Exception as e:
                    print(f"Error deleting {file_path}: {e}")
            
            # Delete the parent directory if it's empty or force remove it
            try:
                if parent_dir.exists():
                    shutil.rmtree(parent_dir)
            except Exception as e:
                print(f"Error deleting directory {parent_dir}: {e}")
    
    except Exception as e:
        print(f"Error during cleanup: {e}")


def stream_zip_alt(file_paths: list[Path], zip_filename: str) -> Generator[bytes, None, None]:
    """
    Alternative implementation using zipstream-ng for better streaming.
    This implementation can be swapped in if the basic implementation has issues.
    """
    try:
        import zipstream
        
        zs = zipstream.ZipStream()
        
        for file_path in file_paths:
            if file_path.exists() and file_path.is_file():
                zs.add(file_path, file_path.name)
        
        # Yield chunks from zipstream
        for chunk in zs:
            yield chunk
        
        # Clean up files after streaming
        if file_paths:
            parent_dir = file_paths[0].parent
            for file_path in file_paths:
                try:
                    if file_path.exists():
                        file_path.unlink()
                except:
                    pass
            
            try:
                if parent_dir.exists():
                    shutil.rmtree(parent_dir)
            except:
                pass
    
    except ImportError:
        # Fall back to basic implementation
        yield from stream_zip(file_paths, zip_filename)
