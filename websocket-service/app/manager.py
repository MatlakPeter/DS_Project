from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    """In-memory registry of open sockets, by user id and by role (e.g. all admins)."""

    def __init__(self) -> None:
        self._by_user: dict[str, set[WebSocket]] = defaultdict(set)
        self._by_role: dict[str, set[WebSocket]] = defaultdict(set)

    def add(self, user_id: str, role: str, socket: WebSocket) -> None:
        self._by_user[user_id].add(socket)
        self._by_role[role].add(socket)

    def remove(self, user_id: str, role: str, socket: WebSocket) -> None:
        for registry, key in ((self._by_user, user_id), (self._by_role, role)):
            registry[key].discard(socket)
            if not registry[key]:
                del registry[key]

    async def _send_all(self, sockets, message: dict) -> int:
        delivered = 0
        for socket in list(sockets):
            try:
                await socket.send_json(message)
                delivered += 1
            except Exception:
                pass  # the endpoint removes the socket when it closes
        return delivered

    async def send_to_user(self, user_id: str, message: dict) -> int:
        return await self._send_all(self._by_user.get(user_id, ()), message)

    async def send_to_role(self, role: str, message: dict) -> int:
        return await self._send_all(self._by_role.get(role, ()), message)
