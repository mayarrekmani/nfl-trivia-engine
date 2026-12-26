"""What a card shows (H4). Every number comes from stored rows; history is a fixed template.

A stat the data does not hold (completion %, passer rating, targets, passes defended) is left out.
"""

from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import Card, CardPhoto, Player, PlayerBio, Team
from app.engine import tuning as t
from app.nfl import positions

# group -> (label, column); six to eight per position, only columns we store
STATS: dict[str, tuple[tuple[str, str], ...]] = {
    "QB": (("Pass yards", "passing_yards"), ("Pass TD", "passing_tds"),
           ("Interceptions", "passing_interceptions"), ("Rush yards", "rushing_yards"),
           ("Rush TD", "rushing_tds"), ("Games", "games")),
    "RB": (("Rush yards", "rushing_yards"), ("Rush TD", "rushing_tds"),
           ("Receptions", "receptions"), ("Rec yards", "receiving_yards"),
           ("Rec TD", "receiving_tds"), ("Games", "games")),
    "WR": (("Receptions", "receptions"), ("Rec yards", "receiving_yards"),
           ("Rec TD", "receiving_tds"), ("Rush yards", "rushing_yards"), ("Games", "games")),
    "DEF": (("Tackles", "def_tackles"), ("Sacks", "def_sacks"),
            ("Interceptions", "def_interceptions"), ("Forced fumbles", "def_fumbles_forced"),
            ("Games", "games")),
}  # fmt: skip
STATS["TE"] = STATS["WR"]
STATS["DL"] = STATS["LB"] = STATS["DB"] = STATS["DEF"]
# one headline stat and the level that counts as a milestone season
MILESTONE = {
    "QB": ("passing_yards", 4000, "4,000-yard passing"),
    "RB": ("rushing_yards", 1000, "1,000-yard rushing"),
    "WR": ("receiving_yards", 1000, "1,000-yard receiving"),
    "TE": ("receiving_yards", 1000, "1,000-yard receiving"),
    "DL": ("def_sacks", 10, "10-sack"),
    "LB": ("def_sacks", 10, "10-sack"),
    "DB": ("def_interceptions", 5, "5-interception"),
}
# franchise -> (first season under today's name, the name before it, the code before it)
BEFORE = {
    "LAC": (2017, "San Diego Chargers", "SD"),
    "LV": (2020, "Oakland Raiders", "OAK"),
    "LA": (2016, "St. Louis Rams", "STL"),
    "WAS": (2022, "Washington", "WAS"),
}
COLUMNS = sorted({c for v in STATS.values() for _, c in v} | {"games"})


def _lines(group: str, row: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not row:
        return []
    out = []
    for label, col in STATS[group]:
        v = row.get(col)
        if v is not None:
            out.append({"label": label, "value": float(v) if col == "def_sacks" else int(v)})
    if group in ("WR", "TE") and row.get("receptions"):
        out.insert(
            3,
            {"label": "Yards/catch", "value": round(row["receiving_yards"] / row["receptions"], 1)},
        )
    return out


def _seasons(db: Session, pid: str) -> list[dict[str, Any]]:
    cols = ", ".join(f"SUM(s.{c}) AS {c}" for c in COLUMNS)
    rows = db.execute(
        text(
            f"SELECT s.season, {cols}, "
            "(ARRAY_AGG(s.team_id ORDER BY s.games DESC, s.team_id))[1] AS team "
            "FROM player_season_stats s WHERE s.player_id = :p AND s.season_type = 'REG' "
            "GROUP BY s.season ORDER BY s.season"
        ),
        {"p": pid},
    ).mappings()
    return [dict(r) for r in rows]


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def franchise_name(team_id: str, today: str, season: int) -> str:
    old = BEFORE.get(team_id)
    return old[1] if old and season < old[0] else today


def _code(team_id: str, season: int) -> str:
    old = BEFORE.get(team_id)
    return old[2] if old and season < old[0] else team_id


def history(p: Player, bio: PlayerBio | None, group: str, seasons: list[dict[str, Any]]) -> str:
    """A paragraph from a fixed template and stored rows; claims only what the data supports."""
    if not seasons:
        return f"{p.display_name} has no regular-season stats in our data."
    active = (p.last_season or 0) >= t.BASE_FROM
    first, last = seasons[0]["season"], seasons[-1]["season"]
    teams = list(dict.fromkeys(_code(s["team"], s["season"]) for s in seasons))
    verb = "has played" if active else "played"
    out = [
        f"{p.display_name} {verb} {_plural(len(seasons), 'regular season')} in the NFL, "
        f"{first} to {last}, for {', '.join(teams)}."
    ]
    if bio and bio.draft_year:
        out.append(
            f"Drafted in round {bio.draft_round}, pick {bio.draft_pick}, in {bio.draft_year}"
            f"{' out of ' + bio.college if bio.college else ''}."
        )
    elif bio and bio.rookie_season:
        out.append(f"Went undrafted{' out of ' + bio.college if bio.college else ''}.")
    total = {c: sum(float(s[c] or 0) for s in seasons) for c in COLUMNS}
    career = _lines(group, total)
    out.append(
        "Career: "
        + ", ".join(
            f"{x['value']:,.10g} {x['label'].lower()}" for x in career if x["label"] != "Games"
        )
        + f" in {int(total['games'])} games."
    )  #
    col, level, name = MILESTONE[group]
    n = sum(1 for s in seasons if float(s[col] or 0) >= level)
    if n:
        out.append(f"Reached a {name} season {_plural(n, 'time')}.")
    best = max(seasons, key=lambda s: float(s[col] or 0))
    label = next(lab for lab, c in STATS[group] if c == col).lower()
    out.append(f"Best {label} season: {best['season']} ({float(best[col] or 0):,.10g}).")
    return " ".join(out)


def summary(c: Card) -> dict[str, Any]:
    return {
        "card_id": c.card_id, "player_id": c.player_id, "display_name": c.display_name,
        "position": c.position, "group": positions.group(c.position), "team": c.team_at_edition,
        "series": c.card_series,
        "season_year": c.season_year, "rating": c.overall_rating, "rarity": c.rarity,
        "stats": c.inputs.get("stats"),  # null until the v1.5.0 data reload
    }  # fmt: skip


def detail(db: Session, c: Card) -> dict[str, Any]:
    p = db.get(Player, c.player_id)
    assert p is not None  # the foreign key guarantees it
    group = p.position_group or "WR"
    seasons = _seasons(db, c.player_id)
    this = next((s for s in seasons if s["season"] == c.season_year), None)
    total = {k: sum(float(s[k] or 0) for s in seasons) for k in COLUMNS}
    team = db.get(Team, c.team_at_edition) if c.team_at_edition else None
    photo = None if p.headshot_url else db.get(CardPhoto, c.player_id)
    # a whole-career card is named as the franchise was when the player last played for it
    shown = c.season_year or max(
        (s["season"] for s in seasons if s["team"] == c.team_at_edition), default=p.last_season or 0
    )
    return summary(c) | {
        "team_name": franchise_name(team.team_id, team.name, shown) if team else None,
        "team_color": team.color if team else None,
        "team_color2": team.color2 if team else None,
        "attributes": c.attributes,
        "season_line": _lines(group, this),
        "career_line": _lines(group, total) if seasons else [],
        "history": history(p, db.get(PlayerBio, c.player_id), group, seasons),
        "table": [
            {"season": s["season"], "team": s["team"], **{k: s[k] for k in COLUMNS}}
            for s in seasons
        ],
        "columns": [{"label": lab, "key": k} for lab, k in STATS[group]],
        "rating_source": c.rating_source,
        "formula": f"Custom rating {c.rating_formula_version}",
        "photo": {
            "url": photo.url, "author": photo.author, "license": photo.license,
            "page_url": photo.page_url,
        } if photo else None,
        "headshot": p.headshot_url,
    }  # fmt: skip


def catalogue(db: Session) -> list[dict[str, Any]]:
    return [
        summary(c)
        for c in db.scalars(select(Card).order_by(Card.overall_rating.desc(), Card.card_id))
    ]
