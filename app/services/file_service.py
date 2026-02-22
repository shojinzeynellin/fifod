"""
File service — manages files in the configured storage directory.

GET /api/files returns ONLY image files (task 4.1).
File list results are cached in-memory with a short TTL.
The cache is invalidated automatically by the file watcher on directory changes.
"""
import os
from datetime import datetime, timezone
from pathlib import Path

import aiofiles

from app.config import settings
from app.schemas import FileInfo
from app.services.cache_service import cache

_CACHE_KEY = "files"

IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff", ".tif", ".avif", ".svg"}
)


def _file_dir() -> Path:
    path = Path(settings.FILE_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _entry_to_file_info(entry: os.DirEntry) -> FileInfo:
    stat = entry.stat()
    return FileInfo(
        name=entry.name,
        size=stat.st_size,
        modified_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
    )


async def list_files() -> list[FileInfo]:
    """
    Return metadata for image files only (per task 4.1).
    Results are cached for CACHE_FILES_TTL seconds; the watcher invalidates
    the cache on any directory change.
    """
    cached = await cache.get(_CACHE_KEY)
    if cached is not None:
        return cached

    directory = _file_dir()
    result: list[FileInfo] = [
        _entry_to_file_info(entry)
        for entry in os.scandir(directory)
        if entry.is_file()
        and Path(entry.name).suffix.lower() in IMAGE_EXTENSIONS
    ]
    result.sort(key=lambda f: f.name)

    await cache.set(_CACHE_KEY, result, ttl=settings.CACHE_FILES_TTL)
    return result


async def file_exists(name: str) -> bool:
    """Check the actual filesystem (bypasses cache for accuracy)."""
    path = _file_dir() / name
    return path.is_file()


async def save_upload(filename: str, data: bytes) -> FileInfo:
    """Persist uploaded bytes and return the file's metadata."""
    path = _file_dir() / filename
    async with aiofiles.open(path, "wb") as f:
        await f.write(data)

    stat = path.stat()
    await cache.invalidate(_CACHE_KEY)

    return FileInfo(
        name=filename,
        size=stat.st_size,
        modified_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
    )
