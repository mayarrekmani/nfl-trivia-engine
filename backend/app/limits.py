"""Per-visitor request limits, so one person cannot overload the API."""

import hmac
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
    "/connections/start",
    "/endless/next",
    "/season/sim",  # up to a whole season in one call
    "/dreamteam/start",
    "/grid/start",
    "/daily/run",
    "/daily/share",
}
# password hashing: slow to guess and costly to serve
AUTH_PATHS = {"/account/signup", "/account/login", "/account/password", "/account/delete"}
AUTH_PER_MINUTE = 10
REPORTS_PER_MINUTE = 10
NEW_ROUNDS_PER_MINUTE = 60  # one reroll can take three
OTHER_PER_MINUTE = 240  # the name suggestions send a request per typing pause


def visitor(scope: Scope) -> str:
    headers = Headers(scope=scope)
    raw = headers.get(settings.client_ip_header) if settings.client_ip_header else None
    secret = settings.proxy_secret
    if secret and hmac.compare_digest(headers.get("x-proxy-secret", "").encode(), secret.encode()):
        raw = headers.get("x-visitor-ip") or raw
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
        self.counts: Counter[tuple[str, str]] = Counter()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not settings.rate_limit:
            return await self.app(scope, receive, send)
        now = time.time()
        if int(now // 60) != self.minute:
            self.minute = int(now // 60)
            self.counts.clear()
        path = scope["path"]
        kind, limit = "other", OTHER_PER_MINUTE
        if path == "/health":  # its own count, so play never uses up a keep-alive's (R1121)
            kind = "health"
        elif path in NEW_ROUND_PATHS:
            kind, limit = "round", NEW_ROUNDS_PER_MINUTE
        elif path == "/game/report":
            kind, limit = "report", REPORTS_PER_MINUTE
        elif path in AUTH_PATHS:
            kind, limit = "auth", AUTH_PER_MINUTE
        key = (visitor(scope), kind)
        self.counts[key] += 1
        if self.counts[key] <= limit:
            return await self.app(scope, receive, send)
        refused = JSONResponse(
            {"detail": "Too many requests. Wait a minute, then try again."},
            status_code=429,
            headers={"Retry-After": str(60 - int(now % 60))},
        )
        await refused(scope, receive, send)
