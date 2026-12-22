"""Everything the prize wheel can land on: the values of each pack, who matches, and the labels.

Every rule reads stored data only. Matching happens in Python over one roster query
(`dreamteam.roster`), so checking that a wedge can be played costs no extra queries.
"""

import json
import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from string import ascii_uppercase
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.nfl.data import FIRST_SEASON
from app.nfl.names import normalize, strip_suffix

THEMES: dict[str, list[str]] = json.loads(Path(__file__).with_name("themes.json").read_text())
# 1999 counts with the 2000s: it is the only season of the nineties in the data
DECADES = {"2000s": (1999, 2009), "2010s": (2010, 2019), "2020s": (2020, 2029)}
ERAS = ("1999-2004", "2005-2009", "2010-2014", "2015-2019", "2020-2024", "2025-2029")
DRAFTED = {"1990s": (1990, 1999), "2000s": (2000, 2009), "2010s": (2010, 2019),
           "2020s": (2020, 2029)}  # fmt: skip
ROUNDS = ("1", "2", "3", "4", "5", "6", "7", "undrafted")
JERSEYS = ("0-19", "20-39", "40-59", "60-79", "80-99")
POSITIONS = {"QB": ("QB",), "RB": ("RB",), "WR": ("WR",), "TE": ("TE",), "DEF": ("DL", "LB", "DB")}
# name rules: key -> (short label, label)
NAMES = {
    "initials": ("Initials", "First and last name start with the same letter"),
    "son": ("-son", "Last name ends in -son"),
    "suffix": ("Jr / III", "Name ends in Jr., Sr. or a numeral"),
    "double": ("Double", "A double letter in the last name"),
    "shortfirst": ("Short first", "First name of four letters or fewer"),
    "longlast": ("Long last", "Last name of eight letters or more"),
}
# pack -> the constraint types on its wheel
PACKS: dict[str, tuple[str, ...]] = {
    "team": ("team",),
    "college": ("college",),
    "letter": ("lastletter", "firstletter"),
    "decade": ("decade", "era", "drafted"),
    "theme": ("theme", "name"),
}
PACKS["mixed"] = (*(k for kinds in PACKS.values() for k in kinds), "round", "jersey", "position")
# wedge tag and colour group per type
TAGS = {
    "team": ("TEAM", "team"), "college": ("COLLEGE", "college"),
    "lastletter": ("LAST", "letter"), "firstletter": ("FIRST", "letter"),
    "decade": ("DECADE", "era"), "era": ("YEARS", "era"), "drafted": ("DRAFTED", "draft"),
    "round": ("DRAFT", "draft"), "jersey": ("JERSEY", "jersey"), "position": ("PLAYS", "position"),
    "theme": ("WORD", "name"), "name": ("NAME", "name"),
}  # fmt: skip
# college wheel: how many of the best-represented colleges each level draws from
COLLEGES = {"easy": 20, "medium": 40, "hard": 80, "expert": 80}
COMMON_LETTER = 0.04  # easy: only letters at least this share of players have
# short labels for long college names; others are shortened by `short` (docs/data-rules.md)
SHORT_COLLEGES = {
    "Southern California": "USC", "Louisiana State": "LSU", "Brigham Young": "BYU",
    "Texas Christian": "TCU", "Southern Methodist": "SMU", "Central Florida": "UCF",
    "Mississippi State": "Miss St", "North Carolina": "N Carolina",
    "North Carolina State": "NC State", "South Carolina": "S Carolina",
    "Pennsylvania State": "Penn St", "California-Los Angeles": "UCLA",
    "Virginia Tech": "Va Tech", "West Virginia": "W Virginia",
}  # fmt: skip
SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


@dataclass
class Row:
    player_id: str
    name: str
    group: str
    value: float
    last_season: int
    teams: frozenset[str]
    seasons: frozenset[int]
    colleges: frozenset[str]
    draft_year: int | None
    draft_round: int | None
    rookie_season: int | None
    jersey: int | None

    @cached_property
    def words(self) -> list[str]:  # normalising is the slow part, and every letter asks
        return strip_suffix(normalize(self.name)).split() or [""]


def matches(p: Row, kind: str, value: str) -> bool:
    if kind == "all_time":
        return True
    if kind == "team":
        return value in p.teams
    if kind == "college":
        return value in p.colleges
    if kind in ("decade", "era"):
        a, b = DECADES[value] if kind == "decade" else map(int, value.split("-"))
        return any(a <= s <= b for s in p.seasons)
    if kind == "drafted":
        a, b = DRAFTED[value]
        return p.draft_year is not None and a <= p.draft_year <= b
    if kind == "round":
        if value == "undrafted":
            return p.draft_year is None and p.rookie_season is not None
        return p.draft_round == int(value)
    if kind == "jersey":
        a, b = map(int, value.split("-"))
        return p.jersey is not None and a <= p.jersey <= b
    if kind == "position":
        return p.group in POSITIONS[value]
    words = p.words
    first, last = words[0], words[-1]
    if kind == "lastletter":
        return last.startswith(value.lower())
    if kind == "firstletter":
        return first.startswith(value.lower())
    if kind == "theme":
        return bool(set(THEMES[value]) & set(words))
    if value == "suffix":
        return normalize(p.name).split()[-1] in SUFFIXES
    return {
        "initials": first[:1] == last[:1],
        "son": last.endswith("son"),
        "double": bool(re.search(r"(.)\1", last)),
        "shortfirst": len(first) <= 4,
        "longlast": len(last) >= 8,
    }[value]


def values(db: Session, kind: str, rows: list[Row], level: str = "medium") -> list[str]:
    """Every value of one constraint type; some may match nobody (the spin checks)."""
    if kind == "team":
        return list(db.scalars(text("SELECT team_id FROM teams ORDER BY team_id")))
    if kind == "college":
        return list(
            db.scalars(
                text(
                    "SELECT college FROM (SELECT unnest(string_to_array(college, '; ')) AS college "
                    "FROM player_bio WHERE rookie_season >= :f) c "
                    "GROUP BY college ORDER BY count(*) DESC, college LIMIT :n"
                ),
                {"f": FIRST_SEASON, "n": COLLEGES[level]},
            )
        )
    if kind in ("lastletter", "firstletter"):
        letters = list(ascii_uppercase)
        if level == "easy" and rows:
            floor = COMMON_LETTER * len(rows)
            letters = [c for c in letters if sum(matches(p, kind, c) for p in rows) >= floor]
        return letters
    fixed: dict[str, Any] = {
        "theme": THEMES, "name": NAMES, "decade": DECADES, "era": ERAS, "drafted": DRAFTED,
        "round": ROUNDS, "jersey": JERSEYS, "position": POSITIONS,
    }  # fmt: skip
    return list(fixed[kind])


def label(db: Session, kind: str, value: str) -> str:
    """The full sentence shown with the pick."""
    if kind == "team":
        name = db.scalar(text("SELECT name FROM teams WHERE team_id = :t"), {"t": value})
        return f"Played for the {name}"
    if kind == "name":
        return NAMES[value][1]
    if kind == "round":
        return "Went undrafted" if value == "undrafted" else f"Drafted in round {value}"
    return {
        "all_time": "Anyone since 1999",
        "college": f"Went to {value}",
        "lastletter": f"Last name starts with {value}",
        "firstletter": f"First name starts with {value}",
        "decade": f"Played in the {value}",
        "era": f"Played in {value.replace('-', ' to ')}",
        "drafted": f"Drafted in the {value}",
        "jersey": f"Wears a jersey number from {value.replace('-', ' to ')}",
        "position": "Plays defense" if value == "DEF" else f"Plays {value}",
        "theme": f"Name theme: {value.lower()}",
    }[kind]


def short(kind: str, value: str) -> str:
    """What fits on a wedge."""
    if kind == "college":
        name = SHORT_COLLEGES.get(
            value, value.replace(" State", " St").replace("University of ", "")
        )
        return name if len(name) <= 11 else name[:10].rstrip() + "."
    if kind == "name":
        return NAMES[value][0]
    if kind == "round":
        return "Undrafted" if value == "undrafted" else f"Round {value}"
    if kind == "era":
        return value[:5] + value[-2:]
    if kind == "jersey":
        return f"#{value}"
    if kind == "position":
        return "Defense" if value == "DEF" else value
    return value  # team codes, letters, decades and themes are already short


def wedge(db: Session, kind: str, value: str) -> dict[str, str]:
    tag, group = TAGS[kind]
    return {"tag": tag, "group": group, "label": short(kind, value), "full": label(db, kind, value)}
