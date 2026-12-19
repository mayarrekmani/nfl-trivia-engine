"""Download nflverse datasets as raw parquet, up to four at a time."""

import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import nflreadpy  # type: ignore[import-untyped]
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
FIRST_SEASON = 1999
BASE = "https://github.com/nflverse/nflverse-data/releases/download"
# dataset -> release tag whose timestamp.txt says when the source last changed
TAGS = {
    "players": "players",
    "teams": "teams",
    "stats": "stats_player",
    "schedules": "schedules",
}


def source_timestamp(tag: str) -> str | None:
    try:
        with urllib.request.urlopen(f"{BASE}/{tag}/timestamp.txt", timeout=30) as r:
            return str(r.read().decode().strip())
    except OSError:
        return None


def _pull(name: str, seasons: list[int]) -> pd.DataFrame:
    if name == "players":
        df = nflreadpy.load_players()
    elif name == "teams":
        df = nflreadpy.load_teams()
    elif name == "stats":
        df = nflreadpy.load_player_stats(seasons, summary_level="week")
    else:
        df = nflreadpy.load_schedules(seasons)
    return pd.DataFrame(df.to_pandas())


def _fetch_one(name: str, seasons: list[int]) -> tuple[pd.DataFrame, dict[str, Any]]:
    tag = TAGS[name]
    updated = source_timestamp(tag)  # read first: the data is then at least this recent
    df = _pull(name, seasons)
    return df, {"release": tag, "source_updated_at": updated, "rows": len(df)}


def download() -> dict[str, dict[str, Any]]:
    """Replace the raw files only after every dataset has arrived."""
    seasons = list(range(FIRST_SEASON, nflreadpy.get_current_season() + 1))
    with ThreadPoolExecutor(max_workers=4) as pool:
        got = dict(zip(TAGS, pool.map(lambda n: _fetch_one(n, seasons), TAGS), strict=True))
    RAW.mkdir(parents=True, exist_ok=True)
    for name, (df, _) in got.items():
        df.to_parquet(RAW / f"{name}.parquet.tmp", index=False)
    meta = {name: info for name, (_, info) in got.items()}
    # No meta.json while files are swapped, so an interrupted swap cannot be loaded offline.
    (RAW / "meta.json").unlink(missing_ok=True)
    for name in got:
        (RAW / f"{name}.parquet.tmp").replace(RAW / f"{name}.parquet")
    (RAW / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def read_raw() -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, Any]]]:
    frames = {n: pd.read_parquet(RAW / f"{n}.parquet") for n in TAGS}
    return frames, json.loads((RAW / "meta.json").read_text())
