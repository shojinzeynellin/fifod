"""
Watches the file storage directory for changes using watchfiles (inotify / kqueue / FSEvents).
On any change it:
  1. Invalidates the file list cache.
  2. Broadcasts a WebSocket event to all connected clients.
"""
import asyncio
import logging
from pathlib import Path

from watchfiles import Change, awatch

from app.config import settings
from app.services.cache_service import cache
from app.services.ws_manager import ws_manager

logger = logging.getLogger(__name__)

_CHANGE_LABELS = {
    Change.added: "added",
    Change.deleted: "deleted",
    Change.modified: "modified",
}


async def watch_file_directory() -> None:
    """
    Long-running asyncio coroutine. Should be started as a background task
    from the application lifespan handler.
    """
    directory = Path(settings.FILE_DIR)
    directory.mkdir(parents=True, exist_ok=True)

    logger.info("File watcher started on %s", directory)

    try:
        async for raw_changes in awatch(directory):
            kinds = {_CHANGE_LABELS.get(c, "modified") for c, _ in raw_changes}
            detail = next(iter(kinds)) if len(kinds) == 1 else "modified"

            logger.debug("Directory change detected: %s (%d files)", detail, len(raw_changes))

            await cache.invalidate("files")

            await ws_manager.broadcast({"event": "files_updated", "detail": detail})

    except asyncio.CancelledError:
        logger.info("File watcher stopped.")
        raise
    except Exception:
        logger.exception("File watcher crashed — restarting in 5 s")
        await asyncio.sleep(5)
        asyncio.create_task(watch_file_directory())
