"""
WebSocket connection manager.

Clients connect to WS /api/ws/files and receive JSON events whenever the
file directory changes:
  { "event": "files_updated", "detail": "added" | "deleted" | "modified" }
"""
import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time file system notifications.

    This class handles client connections, disconnections, and broadcasting
    messages to all connected clients. It is thread-safe for asyncio usage
    through asyncio.Lock.

    The manager automatically detects and removes dead connections during
    broadcast operations to maintain a clean connection list.

    Attributes:
        _connections (list[WebSocket]): List of active WebSocket connections.
        _lock (asyncio.Lock): Lock for thread-safe operations on connections list.
    """

    def __init__(self) -> None:
        """Initialize an empty connection manager with an asyncio lock."""
        self._connections: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        """
        Accept a new WebSocket connection and add it to the active connections list.

        This method should be called immediately after receiving a new WebSocket
        connection request. It accepts the connection and logs the new connection.

        Args:
            ws (WebSocket): The WebSocket connection to accept and add.
        """
        await ws.accept()
        async with self._lock:
            self._connections.append(ws)
        logger.info("WS client connected. Total: %d", len(self._connections))

    async def disconnect(self, ws: WebSocket) -> None:
        """
        Remove a WebSocket connection from the active connections list.

        This method should be called when a client disconnects (either gracefully
        or due to an error). It safely removes the connection and logs the event.

        Args:
            ws (WebSocket): The WebSocket connection to remove.
        """
        async with self._lock:
            try:
                self._connections.remove(ws)
            except ValueError:
                pass
        logger.info("WS client disconnected. Total: %d", len(self._connections))

    async def broadcast(self, payload: dict[str, Any]) -> None:
        """
        Send a JSON message to all currently connected clients.

        This method attempts to send the message to every active connection.
        If sending to a particular connection fails (e.g., client disconnected),
        that connection is marked as dead and will be removed from the list.

        The method creates a copy of the connections list under lock to avoid
        holding the lock during network I/O operations.

        Args:
            payload (dict[str, Any]): The message payload to broadcast.
                Will be automatically JSON-serialized.
        """
        message = json.dumps(payload)
        async with self._lock:
            targets = list(self._connections)

        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                for ws in dead:
                    try:
                        self._connections.remove(ws)
                    except ValueError:
                        pass


ws_manager = ConnectionManager()