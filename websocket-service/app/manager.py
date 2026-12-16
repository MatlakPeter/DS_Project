from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    """In-memory registry: user_id -> open sockets (one per tab)."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    def add(self, user_id: str, socket: WebSocket) -> None:
        self._connections[user_id].add(socket)

    def remove(self, user_id: str, socket: WebSocket) -> None:
        self._connections[user_id].discard(socket)
        if not self._connections[user_id]:
            del self._connections[user_id]

    async def send_to_user(self, user_id: str, message: dict) -> int:
        delivered = 0
        for socket in list(self._connections.get(user_id, ())):
            try:
                await socket.send_json(message)
                delivered += 1
            except Exception:
                pass  # the endpoint removes the socket when it closes
        return delivered
