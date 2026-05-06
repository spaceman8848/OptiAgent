"""WebSocket connection manager for streaming progress updates."""
import logging
from typing import Dict, List

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time progress streaming."""

    def __init__(self):
        # user_id -> list of WebSocket connections
        self._user_connections: Dict[str, List[WebSocket]] = {}
        self._all_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket, user_id: str = None) -> None:
        """Accept and register a WebSocket connection."""
        await websocket.accept()
        self._all_connections.append(websocket)
        if user_id:
            if user_id not in self._user_connections:
                self._user_connections[user_id] = []
            self._user_connections[user_id].append(websocket)
        logger.info(
            f"[ConnectionManager] Connected user={user_id}, "
            f"total={len(self._all_connections)}"
        )

    def disconnect(self, websocket: WebSocket, user_id: str = None) -> None:
        """Remove a WebSocket connection."""
        if websocket in self._all_connections:
            self._all_connections.remove(websocket)
        if user_id and user_id in self._user_connections:
            conns = self._user_connections[user_id]
            if websocket in conns:
                conns.remove(websocket)
            if not conns:
                del self._user_connections[user_id]
        logger.info(
            f"[ConnectionManager] Disconnected user={user_id}, "
            f"total={len(self._all_connections)}"
        )

    async def send_to_user(self, user_id: str, message: dict) -> None:
        """Send a message to all connections for a specific user."""
        connections = self._user_connections.get(user_id, [])
        dead = []
        for ws in list(connections):
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.debug(f"[ConnectionManager] Send error to user {user_id}: {e}")
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws, user_id)

    async def broadcast(self, message: dict) -> None:
        """Broadcast a message to all connected clients."""
        dead = []
        for ws in list(self._all_connections):
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.debug(f"[ConnectionManager] Broadcast error: {e}")
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    def get_connection_count(self) -> int:
        return len(self._all_connections)

    def get_user_connection_count(self, user_id: str) -> int:
        return len(self._user_connections.get(user_id, []))


# Singleton
_manager = ConnectionManager()


def get_connection_manager() -> ConnectionManager:
    return _manager
