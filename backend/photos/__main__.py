"""python -m photos: record a freely licensed portrait URL for each catalogue player.

Asks the Wikimedia APIs only (Wikipedia lead image, then its Commons licence).
An article counts only
when it is about a football player and states the player's birth date, so a namesake is never used.
Action shots are skipped. Records the URL on Wikimedia, author, licence and Commons page;
never downloads or stores an image. Cached, so a re-run asks nothing new.
Run `python -m ingest` first.
"""

import csv
import html
import json
import re
import time
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import quote

import httpx
import pandas as pd

from fame.wiki import AGENT, PAUSE, _get
from ingest.headshots import CACHE as HEADSHOTS
from ingest.headshots import PLACEHOLDER_LINKS

from .licenses import is_free

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "backend" / "catalogue" / "cards.json"
OUT = Path(__file__).with_name("photos.csv")
PLAYERS = ROOT / "data" / "raw" / "players.parquet"
CACHE = ROOT / "data" / "raw" / "portraits_cache.json"
COLS = ["player_id", "url", "author", "license", "page_url"]
PAGE = (
    "https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1"
    "&prop=pageimages|extracts&piprop=name&exintro=1&explaintext=1&titles={t}"
)
FILE = (
    "https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo"
    "&iiprop=url|extmetadata&iiurlwidth=480&titles=File:{f}"
)
HOSTS = ("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")
# Looked at by eye and refused as action or crowd shots: Jeff Garcia, Aaron Smith,
# Antwaan Randle El, A.J. Hawk, Jordan Cameron, Mario Williams, Andre Johnson, T.J. Houshmandzadeh.
# Look at new portraits before committing them.
REFUSED = {
    "00-0005755",
    "00-0015080",
    "00-0021190",
    "00-0024220",
    "00-0028040",
    "00-0023750",
    "00-0022044",
    "00-0020438",
}
ACTION = re.compile(r"\b(game|vs\.?|against|during|plays?|playing|touchdown|tackle)\b", re.I)


def _plain(s: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).split())


def _born(extract: str, born: date) -> bool:
    month = born.strftime("%B")
    return any(
        d in extract
        for d in (f"{month} {born.day}, {born.year}", f"{born.day} {month} {born.year}")
    )


def find(c: httpx.Client, name: str, born: date) -> dict[str, object] | None:
    for title in (f"{name} (American football)", name):
        pages = _get(c, PAGE.format(t=quote(title))).json()["query"]["pages"]
        page = next(iter(pages.values()))
        extract = page.get("extract", "")
        if "football" in extract.lower() and _born(extract, born):
            break
    else:
        return None
    fname = page.get("pageimage")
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
        or not info.get("thumburl", "").startswith(HOSTS)
        # the description or file name of an action shot says so
        or ACTION.search(_plain(meta.get("ImageDescription", {}).get("value", "")))
        or ACTION.search(fname.replace("_", " "))
    ):
        return None
    return {
        "url": info["thumburl"],
        "author": author[:120],
        "license": lic,
        "page_url": info["descriptionurl"],
    }


def _lacking(names: dict[str, str], people: pd.DataFrame) -> dict[str, str]:
    """The players whose NFL link shows no photo; only they can ever show a portrait."""
    etags: dict[str, str] = json.loads((PLAYERS.parent / HEADSHOTS).read_text())
    shared = Counter(etags.values())
    link = dict(zip(people.gsis_id, people.headshot, strict=True))
    real = {p for p in names if (e := etags.get(link.get(p))) and shared[e] <= PLACEHOLDER_LINKS}
    return {p: n for p, n in names.items() if p not in real}


def main() -> None:
    cards = json.loads(CARDS.read_text(encoding="utf-8"))
    names = {c["player_id"]: c["display_name"] for c in cards}
    people = pd.read_parquet(PLAYERS, columns=["gsis_id", "birth_date", "headshot"])
    dated = people.dropna(subset=["birth_date"])
    pairs = zip(dated.gsis_id, dated.birth_date, strict=True)
    born = {p: date.fromisoformat(str(d)[:10]) for p, d in pairs}
    names = _lacking(names, people)
    cache: dict[str, dict[str, object] | None] = (
        json.loads(CACHE.read_text()) if CACHE.exists() else {}
    )
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=20, headers={"User-Agent": AGENT}) as c:
        try:
            for pid, name in names.items():
                if pid in cache or pid not in born:  # no birth date: cannot be verified
                    continue
                cache[pid] = find(c, name, born[pid])
                time.sleep(PAUSE)
        except httpx.HTTPError as e:
            print("stopped early:", e)
        finally:
            CACHE.write_text(json.dumps(cache))
    rows = [
        {"player_id": p, **v, "author": " ".join(str(v["author"]).split())}
        for p, v in sorted(cache.items())
        if v and p in names and p not in REFUSED
    ]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} of {len(names)} players have a free portrait (of those without a headshot)")


if __name__ == "__main__":
    main()
