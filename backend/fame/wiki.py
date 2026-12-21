"""Wikipedia pageviews, the only network use. Free API, no key; cached so a re-run asks nothing.

Wikimedia rejects a User-Agent without a contact URL. Set FAME_CONTACT to yours; the default is
a placeholder that happens to be accepted.
"""

import json
import os
import time
from pathlib import Path

import httpx

CACHE = Path(__file__).resolve().parents[2] / "data" / "raw" / "fame_views.json"
AGENT = (
    f"nfl-trivia-fame/1.0 ({os.environ.get('FAME_CONTACT', 'https://example.org/nfl-trivia-fame')})"
)
VIEWS = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/"
    "user/{title}/monthly/{start}/{end}"
)
SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
PAUSE = 0.2  # five requests a second; a 429 backs off and retries


def _get(c: httpx.Client, url: str) -> httpx.Response:
    for wait in (5, 15, 45, 0):
        r = c.get(url)
        if r.status_code != 429 or not wait:
            return r
        time.sleep(wait)
    return r


def _article(c: httpx.Client, title: str) -> str | None:
    """The canonical article behind a title (redirects followed), only if it says American football.

    Views of a redirect page count only the redirect's own hits, so views must use this title.
    """
    r = _get(c, SUMMARY.format(title=title))
    if r.status_code != 200:
        return None
    j = r.json()
    text = f"{j.get('description', '')} {j.get('extract', '')[:200]}".lower()
    ok = j.get("type") == "standard" and "american football" in text
    return str(j["titles"]["canonical"]) if ok else None


def _count(c: httpx.Client, title: str, start: str, end: str) -> int | None:
    r = _get(c, VIEWS.format(title=title, start=start, end=end))
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return sum(i["views"] for i in r.json()["items"])


def _save(cache: dict[str, int | None]) -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache))


def views(names: dict[str, str], start: str, end: str) -> dict[str, int]:
    """player_id -> views of the player's article, or nothing when no article is certain."""
    cache: dict[str, int | None] = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    with httpx.Client(timeout=20, headers={"User-Agent": AGENT}) as c:
        try:
            for pid, name in names.items():
                if pid in cache:
                    continue
                base = name.replace(" ", "_").replace("/", "%2F")
                art = _article(c, f"{base}_(American_football)") or _article(c, base)
                cache[pid] = _count(c, art, start, end) if art else None
                if len(cache) % 200 == 0:  # a stopped run keeps its progress
                    _save(cache)
                time.sleep(PAUSE)
        except httpx.HTTPError:
            pass  # unreachable or refused: keep what is cached, the caller falls back
    _save(cache)
    return {k: v for k, v in cache.items() if v}
