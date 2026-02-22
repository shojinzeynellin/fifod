"""
FiFoD — Files For Device
FastAPI application entry point.
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.auth.router import router as auth_router
from app.routers.attachments import router as attachments_router
from app.routers.devices import router as devices_router
from app.routers.files import router as files_router
from app.routers.tasks import router as tasks_router
from app.services.task_service import fail_stale_tasks
from app.services.watcher_service import watch_file_directory
from app.services.ws_manager import ws_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await fail_stale_tasks()

    watcher_task = asyncio.create_task(watch_file_directory())
    logger.info("Application startup complete.")

    yield

    watcher_task.cancel()
    try:
        await watcher_task
    except asyncio.CancelledError:
        pass
    logger.info("Application shutdown complete.")


app = FastAPI(
    title="FiFoD — Files For Device",
    description=(
        "REST service for managing file attachments to devices sourced from an "
        "external device farm API. Includes JWT auth, tag filtering, WebSocket "
        "file-change events, caching, and background image processing tasks."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router, prefix="/api")
app.include_router(devices_router, prefix="/api")
app.include_router(files_router, prefix="/api")
app.include_router(attachments_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")


@app.websocket("/api/ws/files")
async def websocket_files(ws: WebSocket):
    """
    WebSocket endpoint for real-time file directory change events.

    Connect with any WS client:
        ws://localhost:8000/api/ws/files

    Events pushed by the server:
        { "event": "files_updated", "detail": "added" | "deleted" | "modified" }
    """
    await ws_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(ws)


@app.get("/healthz", tags=["Health"])
async def healthcheck():
    return {"status": "ok"}
