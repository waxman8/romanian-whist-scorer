"""The live table: the latest snapshot and every screen that is watching it.

Nothing here is saved. The scorer's browser owns the game, and it sends the game
again whenever the server has restarted.
"""

from __future__ import annotations

import asyncio

from fastapi import WebSocket

SEND_TIMEOUT_SECONDS = 2


class Table:
    def __init__(self) -> None:
        self.state: dict | None = None
        self._screens: set[WebSocket] = set()

    async def connect(self, screen: WebSocket) -> None:
        await screen.accept()
        self._screens.add(screen)
        await screen.send_json(self._message())

    def disconnect(self, screen: WebSocket) -> None:
        self._screens.discard(screen)

    async def publish(self, state: dict) -> None:
        self.state = state
        await asyncio.gather(*(self._send(screen) for screen in list(self._screens)))

    async def _send(self, screen: WebSocket) -> None:
        try:
            # A TV that dropped off the Wi-Fi must not hold up the scorer.
            await asyncio.wait_for(screen.send_json(self._message()), SEND_TIMEOUT_SECONDS)
        except Exception:
            self.disconnect(screen)

    def _message(self) -> dict:
        return {"type": "state", "state": self.state}
