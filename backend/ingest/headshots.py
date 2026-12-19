"""Find which headshot links show a real photo, with HEAD requests only (no image is downloaded).

The image host answers 200 with one generic helmet picture for players it has no photo of, so a
status check is not enough: a picture shared by many different links is a placeholder.
"""

import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx
import pandas as pd

from .download import RAW

CACHE = "headshots.json"
WORKERS = 16
PLACEHOLDER_LINKS = 10  # more distinct links than this with one ETag means a placeholder
MAX_FAILED_SHARE = 0.05


class HeadshotCheckFailed(Exception):
    pass


def resize(url: pd.Series) -> pd.Series:
    """Ask the host for a 480px version; originals run to several megabytes."""
    return url.str.replace("/f_auto,q_auto/", "/f_auto,q_auto,w_480/", regex=False)


def fetch_etags(urls: list[str]) -> dict[str, str | None]:
    """ETag per link, "" when the link is broken, None when the host gave no usable answer."""

    def one(url: str) -> str | None:
        for _ in range(2):
            try:
                r = client.head(url)
            except httpx.HTTPError:
                continue
            if r.status_code < 500 and r.status_code not in (401, 403, 429):
                is_image = r.headers.get("content-type", "").startswith("image/")
                return r.headers.get("etag", url) if r.status_code == 200 and is_image else ""
        return None

    with (
        httpx.Client(timeout=20, limits=httpx.Limits(max_connections=WORKERS)) as client,
        ThreadPoolExecutor(WORKERS) as pool,
    ):
        return dict(zip(urls, pool.map(one, urls), strict=True))


def real_photos(urls: list[str], offline: bool) -> set[str]:
    """The links that show a real photo. Results are cached per link in data/raw."""
    path = RAW / CACHE
    known: dict[str, str] = json.loads(path.read_text()) if path.exists() else {}
    if new := [u for u in urls if u not in known]:
        if offline:
            raise HeadshotCheckFailed(f"{len(new)} headshots never checked; run without --offline")
        got = fetch_etags(new)
        known |= {u: e for u, e in got.items() if e is not None}
        path.write_text(json.dumps(known))
        failed = sum(e is None for e in got.values())
        if failed > MAX_FAILED_SHARE * len(urls):
            raise HeadshotCheckFailed(f"{failed} of {len(urls)} headshot checks got no answer")
    shared = Counter(known.values())
    ok = {u for u in urls if known.get(u) and shared[known[u]] <= PLACEHOLDER_LINKS}
    print(f"headshots: {len(ok)} real photos, {len(urls) - len(ok)} placeholders or broken links")
    return ok


def verify(raw: dict[str, pd.DataFrame], offline: bool) -> None:
    """Keep a link only for players with statistics whose photo is real; clear all others."""
    p = raw["players"]
    url = p.headshot.where(p.gsis_id.isin(raw["stats"].player_id))
    # Originals are checked, because the host builds each resized version on its first request.
    real = url.isin(real_photos(sorted(set(url.dropna())), offline))
    p["headshot"] = resize(url).where(real)
