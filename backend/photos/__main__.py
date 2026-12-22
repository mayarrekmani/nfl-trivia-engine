"""python -m photos: record a freely licensed photo URL for each catalogue player.

Asks the Wikimedia APIs only (Wikipedia lead image, then its Commons licence). Records the URL on
upload.wikimedia.org, author, licence and Commons page; never downloads or stores an image.
Cached, so a re-run asks nothing new. `action` is a guess from the file's own description.
"""

import csv
import html
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import httpx

from fame.wiki import AGENT, PAUSE, _article, _get

from .licenses import is_free

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "backend" / "catalogue" / "cards.json"
OUT = Path(__file__).with_name("photos.csv")
CACHE = ROOT / "data" / "raw" / "photos_cache.json"
COLS = ["player_id", "url", "author", "license", "page_url", "action"]
PAGE = (
    "https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1"
    "&prop=pageimages&piprop=name&titles={t}"
)
FILE = (
    "https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo"
    "&iiprop=url|extmetadata&iiurlwidth=480&titles=File:{f}"
)
ACTION = re.compile(r"\b(game|vs\.?|against|during|plays?|playing|touchdown|tackle)\b", re.I)


def _plain(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def find(c: httpx.Client, name: str) -> dict[str, object] | None:
    base = name.replace(" ", "_").replace("/", "%2F")
    title = _article(c, f"{base}_(American_football)") or _article(c, base)
    if not title:
        return None
    pages = _get(c, PAGE.format(t=quote(title))).json()["query"]["pages"]
    fname = next(iter(pages.values())).get("pageimage")
    if not fname or not fname.lower().endswith((".jpg", ".jpeg", ".png")):
        return None
    pages = _get(c, FILE.format(f=quote(fname))).json()["query"]["pages"]
    info = (next(iter(pages.values())).get("imageinfo") or [None])[0]
    if not info:
        return None
    meta = info["extmetadata"]
    lic = _plain(meta.get("LicenseShortName", {}).get("value", ""))
    author = _plain(meta.get("Artist", {}).get("value", ""))
    if (
        not is_free(lic)
        or not author
        or not info.get("thumburl", "").startswith("https://upload.wikimedia.org/")
    ):
        return None
    desc = _plain(meta.get("ImageDescription", {}).get("value", ""))
    return {
        "url": info["thumburl"],
        "author": author[:120],
        "license": lic,
        "page_url": info["descriptionurl"],
        "action": bool(ACTION.search(desc)),
    }


def main() -> None:
    cards = json.loads(CARDS.read_text(encoding="utf-8"))
    names = {c["player_id"]: c["display_name"] for c in cards}
    dup = {n for n in names.values() if list(names.values()).count(n) > 1}
    cache: dict[str, dict[str, object] | None] = (
        json.loads(CACHE.read_text()) if CACHE.exists() else {}
    )
    with httpx.Client(timeout=20, headers={"User-Agent": AGENT}) as c:
        try:
            for pid, name in names.items():
                if pid in cache or name in dup:  # same-name players: never guess
                    continue
                cache[pid] = find(c, name)
                time.sleep(PAUSE)
        except httpx.HTTPError as e:
            print("stopped early:", e)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache))
    rows = [{"player_id": p, **v} for p, v in sorted(cache.items()) if v and p in names]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)
    action = sum(bool(r["action"]) for r in rows)
    print(f"{len(rows)} of {len(names)} players have a free photo; {action} look like action shots")


main()
