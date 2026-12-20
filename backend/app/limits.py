"""Per-visitor request limits, so one person cannot overload the API."""

import time
from collections import Counter
from ipaddress import IPv6Address, ip_address, ip_network

from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.config import settings

# the expensive calls
NEW_ROUND_PATHS = {
    "/game/session",
    "/game/generate",
    "/game/next",
    "/detective/start",
    "/dreamteam/start",
    "/grid/start",
    "/daily/start",
    "/daily/share",
}
NEW_ROUNDS_PER_MINUTE = 60  # one reroll can take three
OTHER_PER_MINUTE = 240  # the name suggestions send a request per typing pause


def visitor(scope: Scope) -> str:
    raw = Headers(scope=scope).get(settings.client_ip_header) if settings.client_ip_header else None
    host = raw or (scope["client"][0] if scope.get("client") else "")
    try:
        ip = ip_address(host.strip())
    except ValueError:
        return host[:64]
    if isinstance(ip, IPv6Address):
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ip_network((ip, 64), strict=False))  # one home or phone owns a whole /64
    return str(ip)


class RateLimit:
    # shortcut: counts live in this process, use a shared store when running several workers
    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.minute = 0
        self.counts: Counter[tuple[str, bool]] = Counter()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not settings.rate_limit:
            return await self.app(scope, receive, send)
        now = time.time()
        if int(now // 60) != self.minute:
            self.minute = int(now // 60)
            self.counts.clear()
        new_round = scope["path"] in NEW_ROUND_PATHS
        key = (visitor(scope), new_round)
        self.counts[key] += 1
        if self.counts[key] <= (NEW_ROUNDS_PER_MINUTE if new_round else OTHER_PER_MINUTE):
            return await self.app(scope, receive, send)
        refused = JSONResponse(
            {"detail": "Too many requests. Wait a minute, then try again."},
            status_code=429,
            headers={"Retry-After": str(60 - int(now % 60))},
        )
        await refused(scope, receive, send)
