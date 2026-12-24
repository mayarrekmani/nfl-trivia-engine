"""The anonymous browser behind this request (`x-player`), for round ownership."""

import uuid
from contextvars import ContextVar

from starlette.types import ASGIApp, Receive, Scope, Send

player: ContextVar[uuid.UUID | None] = ContextVar("player", default=None)


class Caller:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        raw = dict(scope.get("headers", [])).get(b"x-player", b"")
        try:
            value = uuid.UUID(raw.decode("ascii"))
        except ValueError:  # includes a missing header and non-ASCII bytes
            value = None
        token = player.set(value)
        try:
            await self.app(scope, receive, send)
        finally:
            player.reset(token)
