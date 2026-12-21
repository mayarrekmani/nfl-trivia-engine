"""Synthetic, deterministic league with invented names. Bulk inserted; no network, no real data."""

import hashlib
import random
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Engine, insert
from sqlalchemy.orm import Session

from app.db.models import (
    DataImport,
    Game,
    Player,
    PlayerAlias,
    PlayerBio,
    PlayerCareerStats,
    PlayerFame,
    PlayerSeasonStats,
    PlayerTeamHistory,
    Team,
)

FIRST_SEASON = 2013
LATEST = 2024  # unfinished: no Super Bowl result
CUTOFF = 2023  # last season with a Super Bowl result
TEAMS = ["ALP", "BAY", "CRG", "DLT", "EMB", "FLT", "GRV", "HRB"]
EMPTY_TEAM = "ZZZ"  # exists, but nobody ever played for it
PAIR_NAME = "Jaylen Brooks"  # two different WRs share it
FATHER_NAME = "Gideon Stroudmann"  # "Gideon Stroudmann Jr." is a separate player
LATE_NAME = "Quentin Latebloom"  # only has a season after the cutoff
RELEASE = "test-release-1"

# group -> (positions, head count)
GROUPS: dict[str, tuple[list[str], int]] = {
    "QB": (["QB"], 60),
    "RB": (["RB", "FB"], 90),
    "WR": (["WR"], 120),
    "TE": (["TE"], 50),
    "DL": (["DE", "DT"], 90),
    "LB": (["ILB", "OLB"], 80),
    "DB": (["CB", "S"], 110),
    "OL": (["T", "G", "C"], 30),
    "K": (["K"], 10),
}
FIRSTS = [
    "Terrell", "Marcus", "Dario", "Kellan", "Rémy", "Anton", "Bastian", "Corwin", "Delmar",
    "Efrain", "Fabian", "Gideon", "Hollis", "Idris", "Joaquín", "Kasimir", "Leopold", "Matteo",
    "Nolan", "Osric", "Percival", "Quill", "Rafferty", "Silas", "Tobias", "Ulrich", "Vance",
    "Wystan", "Xavion", "Yosef", "Zane", "Andre", "Bryce", "Cassius", "Dashiell",
]  # fmt: skip
LASTS = [
    "Okafor", "Brandt", "Castellan", "Delacroix", "Eriksen", "Fontaine", "Garrity", "Hollowell",
    "Ibarra", "Jorgensen", "Kowalczyk", "Lindqvist", "Montalvo", "Núñez", "Oyelaran", "Prescott",
    "Quillfeather", "Rousseau", "Sandoval", "Thackeray", "Underhill", "Vasquez", "Whitlock",
    "Xiong", "Yarborough", "Zielinski", "Abernathy", "Blackthorn", "Calloway", "Dunmore",
    "Ellison", "Faulkner", "Gallagher", "Hargrove", "Iverson", "Jessup", "Kingsley", "Lockridge",
    "Mercado", "Nightingale", "Ostrander", "Pemberton", "Radcliffe", "Stroud", "Tennyson",
]  # fmt: skip
SUFFIXES = ["Jr.", "Sr.", "II", "III"]
COLLEGES = ["Northfield", "Lakeside", "Ridgeway", "Harbor", "Summit", "Prairie"]
NICKS = ["Big Mo", "The Wall", "Sticky", "Rocket", "Ghost", "Deuce", "Hammer", "Tank"]


def _hid(i: int) -> str:
    return f"00-{i:07d}"


def season_stats(group: str, talent: float, games: int, rng: random.Random) -> dict[str, Any]:
    """Counting stats for one team stint; zero outside the position's categories."""
    g = games
    n = rng.uniform(0.7, 1.25)
    s: dict[str, Any] = {"games": g}
    if group == "QB":
        py = int(g * (50 + 220 * talent) * n)
        s |= {
            "passing_yards": py,
            "passing_tds": int(py / rng.uniform(110, 170)),
            "passing_interceptions": int(py / rng.uniform(200, 330)),
            "rushing_yards": int(g * rng.uniform(0, 18)),
            "rushing_tds": int(g * rng.uniform(0, 0.12)),
        }
    elif group == "RB":
        ry = int(g * (8 + 75 * talent) * n)
        rec_y = int(g * (3 + 28 * talent) * rng.uniform(0.5, 1.4))
        s |= {
            "rushing_yards": ry,
            "rushing_tds": int(ry / rng.uniform(70, 140)),
            "receptions": int(rec_y / rng.uniform(7, 10)),
            "receiving_yards": rec_y,
            "receiving_tds": int(rec_y / rng.uniform(150, 300)),
        }
    elif group in ("WR", "TE"):
        scale = 78 if group == "WR" else 55
        ry = int(g * (4 + scale * talent) * n)
        s |= {
            "receiving_yards": ry,
            "receptions": int(ry / rng.uniform(10, 14)),
            "receiving_tds": int(ry / rng.uniform(90, 160)),
            "rushing_yards": int(g * rng.uniform(0, 4)) if group == "WR" else 0,
            "rushing_tds": 0,
        }
    elif group in ("DL", "LB"):
        s["def_sacks"] = Decimal(round(g * (0.05 + 0.75 * talent) * n * 2) / 2).quantize(
            Decimal("0.1")
        )
        s["def_interceptions"] = int(g * rng.uniform(0, 0.1)) if group == "LB" else 0
    elif group == "DB":
        s["def_interceptions"] = int(g * (0.02 + 0.2 * talent) * n * rng.uniform(0.5, 2.0))
    # derived, not drawn: the rest of the league must not change
    if group in ("DL", "LB", "DB"):
        s["def_tackles"] = int(g * (1 + 7 * talent))
        s["def_fumbles_forced"] = int(g * talent * 0.2)
    else:
        yards = s.get("rushing_yards", 0) + s.get("receiving_yards", 0)
        tds = s.get("rushing_tds", 0) + s.get("receiving_tds", 0)
        points = (yards + s.get("passing_yards", 0) * 0.4) / 10 + tds * 6 + s.get("receptions", 0)
        s["fantasy_points_ppr"] = Decimal(str(round(points, 2)))
    return s


def _bulk(session: Session, model: Any, rows: list[dict[str, Any]]) -> None:
    for i in range(0, len(rows), 2000):
        session.execute(insert(model), rows[i : i + 2000])


def _make_players(rng: random.Random) -> list[dict[str, Any]]:
    players: list[dict[str, Any]] = []
    used: set[str] = {PAIR_NAME, LATE_NAME, FATHER_NAME}
    n = 0

    def add(name: str, group: str, pos: str, first: int, last: int, **extra: Any) -> None:
        nonlocal n
        n += 1
        pid = _hid(n)
        first_name, _, rest = name.partition(" ")
        head = None if rng.random() < 0.12 else f"https://img.example.test/h/{_digest(pid)}.png"
        players.append(
            {
                "player_id": pid,
                "display_name": name,
                "first_name": first_name,
                "last_name": rest,
                "position": pos,
                "position_group": group,
                "birth_date": date(
                    1985 + rng.randint(0, 14), rng.randint(1, 12), rng.randint(1, 28)
                ),
                "headshot_url": head,
                "first_season": first,
                "last_season": last,
                "active": last == LATEST,
                "talent": rng.random() ** 1.6,
                "nick": rng.choice(NICKS) if rng.random() < 0.25 else None,
            }
            | extra
        )

    def career() -> tuple[int, int]:
        start = rng.randint(FIRST_SEASON, LATEST)
        return start, min(LATEST, start + rng.choice([0, 1, 2, 3, 4, 5, 7, 9, 11]))

    for group, (positions, count) in GROUPS.items():
        for _ in range(count):
            while True:
                name = f"{rng.choice(FIRSTS)} {rng.choice(LASTS)}"
                if rng.random() < 0.08:
                    name += f" {rng.choice(SUFFIXES)}"
                if name not in used:
                    used.add(name)
                    break
            add(name, group, rng.choice(positions), *career())
    for _ in range(2):  # the shared name: two strong receivers, full-length careers
        add(PAIR_NAME, "WR", "WR", FIRST_SEASON, LATEST, force_talent=0.9)
    # father and son: a strong receiver and a weak one carrying the "Jr." suffix
    add(FATHER_NAME, "WR", "WR", FIRST_SEASON, LATEST, force_talent=0.95)
    add(FATHER_NAME + " Jr.", "WR", "WR", FIRST_SEASON, FIRST_SEASON + 1, force_talent=0.001)
    add(LATE_NAME, "WR", "WR", LATEST, LATEST, force_talent=1.0, late=True)
    for p in players:
        p["talent"] = p.pop("force_talent", p["talent"])
    return players


def _bio(i: int, p: dict[str, Any]) -> dict[str, Any]:
    """Made from the row number, so the rest of the league does not change."""
    drafted = i % 7 != 0
    return {
        "player_id": p["player_id"],
        "college": f"{COLLEGES[i % len(COLLEGES)]} College",
        "draft_year": p["first_season"] if drafted else None,
        "draft_round": i % 7 if drafted else None,
        "draft_pick": i % 250 + 1 if drafted else None,
        "height": 68 + i % 12,
        "weight": 180 + i % 130,
        "jersey_number": i % 99 + 1,
        "rookie_season": p["first_season"],
    }


def _digest(pid: str) -> str:
    return hashlib.sha1(pid.encode()).hexdigest()[:12]


def _norm(name: str) -> str:
    """The factory's alias normalisation: the app must normalise answers the same way."""
    import re
    import unicodedata

    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", "", s)
    toks = [t for t in s.split() if t]
    if len(toks) > 2 and toks[-1] in {"jr", "sr", "ii", "iii", "iv"}:
        toks.pop()
    return " ".join(toks)


def _fame(
    players: list[dict[str, Any]], seasons: dict[tuple[Any, ...], dict[str, Any]]
) -> list[dict[str, Any]]:
    """Famous = talented and long-lived, with a photo; the top 150 are easy, the next 300 medium."""
    games: dict[str, int] = {}
    for r in seasons.values():
        games[r["player_id"]] = games.get(r["player_id"], 0) + r["games"]
    ranked = sorted(
        (p for p in players if p["headshot_url"] and games.get(p["player_id"], 0) >= 16),
        key=lambda p: (-p["talent"] * games[p["player_id"]], p["player_id"]),
    )
    return [
        {
            "player_id": p["player_id"],
            "fame_score": Decimal(100 - 100 * i // len(ranked)),
            "tier": "easy" if i < 150 else "medium" if i < 450 else "hard",
            "sources": "perf",
        }
        for i, p in enumerate(ranked)
    ]


def build_league(session: Session) -> None:
    """Insert the whole league (one transaction; the caller commits)."""
    rng = random.Random(1999)
    session.add(
        DataImport(
            source="nflverse",
            dataset="stats",
            source_release=RELEASE,
            source_updated_at=datetime(2025, 1, 1, tzinfo=UTC),
            row_count=1,
        )
    )
    teams = [*TEAMS, EMPTY_TEAM]
    _bulk(
        session,
        Team,
        [
            {"team_id": t, "name": f"{t} City", "nickname": f"{t}ers", "logo_url": None}
            for t in teams
        ],
    )
    players = _make_players(rng)
    aliases, seasons, history, careers = [], [], [], []
    for p in players:
        seen = {_norm(p["display_name"])}
        aliases.append(
            {
                "player_id": p["player_id"],
                "alias": p["display_name"],
                "normalized": _norm(p["display_name"]),
            }
        )
        suffix = p["display_name"].rsplit(" ", 1)[-1]
        if suffix in SUFFIXES:  # ingestion stores the name with its suffix too
            full = _norm(p["display_name"].rsplit(" ", 1)[0]) + " " + suffix.lower().strip(".")
            if full not in seen:
                aliases.append(
                    {
                        "player_id": p["player_id"],
                        "alias": p["display_name"],
                        "normalized": full,
                    }
                )
        if p["nick"] and _norm(p["nick"]) not in seen:
            aliases.append(
                {"player_id": p["player_id"], "alias": p["nick"], "normalized": _norm(p["nick"])}
            )
        team = rng.choice(TEAMS)
        cum: dict[str, dict[str, Any]] = {}
        for season in range(p["first_season"], p["last_season"] + 1):
            games = rng.randint(3, 9) if season == LATEST else rng.randint(5, 17)
            if p.get("late"):
                games = 9
            if rng.random() < 0.2:
                team = rng.choice(TEAMS)
            stints = [(team, games)]
            if games >= 6 and rng.random() < 0.25:  # mid-season trade
                other = rng.choice([t for t in TEAMS if t != team])
                a = rng.randint(2, games - 2)
                stints = [(team, a), (other, games - a)]
                team = other
            rows = []
            for t, g in stints:
                st = season_stats(p["position_group"], p["talent"], g, rng)
                rows.append(("REG", t, st))
            if season < LATEST and rng.random() < 0.3:
                # playoff run; sometimes with a team the player only joined for it
                t = rng.choice(TEAMS) if rng.random() < 0.15 else stints[-1][0]
                g = rng.randint(1, 3)
                rows.append(("POST", t, season_stats(p["position_group"], p["talent"], g, rng)))
            for stype, t, st in rows:
                seasons.append(
                    {
                        "player_id": p["player_id"],
                        "season": season,
                        "season_type": stype,
                        "team_id": t,
                    }
                    | st
                )
                history.append(
                    {
                        "player_id": p["player_id"],
                        "team_id": t,
                        "season": season,
                        "season_type": stype,
                        "games": st["games"],
                    }
                )
                c = cum.setdefault(stype, {})
                for k, v in st.items():
                    c[k] = c.get(k, 0) + v
            for stype, c in cum.items():
                if any(r[0] == stype for r in rows):
                    careers.append(
                        {
                            "player_id": p["player_id"],
                            "season_type": stype,
                            "season_through": season,
                        }
                        | dict(c)
                    )
    # the same (player, team, season, type) can appear twice after a team change: keep one
    uniq: dict[tuple[Any, ...], dict[str, Any]] = {}
    for h in history:
        k = (h["player_id"], h["team_id"], h["season"], h["season_type"])
        if k in uniq:
            uniq[k]["games"] += h["games"]
        else:
            uniq[k] = h
    merged: dict[tuple[Any, ...], dict[str, Any]] = {}
    for r in seasons:
        k = (r["player_id"], r["season"], r["season_type"], r["team_id"])
        if k in merged:
            for c, v in r.items():
                if c not in ("player_id", "season", "season_type", "team_id"):
                    merged[k][c] += v
        else:
            merged[k] = r
    _bulk(
        session,
        Player,
        [{k: v for k, v in p.items() if k not in ("talent", "nick", "late")} for p in players],
    )
    _bulk(session, PlayerAlias, aliases)
    _bulk(session, PlayerBio, [_bio(i, p) for i, p in enumerate(players)])
    _bulk(session, PlayerSeasonStats, list(merged.values()))
    _bulk(session, PlayerFame, _fame(players, merged))
    _bulk(session, PlayerTeamHistory, list(uniq.values()))
    _bulk(session, PlayerCareerStats, careers)
    games_rows = []
    for season in range(FIRST_SEASON, LATEST + 1):
        done = season < LATEST
        reg = {"season": season, "season_type": "REG", "game_type": "REG", "home_team": TEAMS[0],
               "away_team": TEAMS[1], "home_score": 20, "away_score": 17}  # fmt: skip
        games_rows.append(reg | {"game_id": f"{season}_REG_1", "week": 1})
        for week, gt in ((19, "WC"), (20, "DIV"), (21, "CON"), (22, "SB")):
            if gt != "SB" and not done:
                continue  # the unfinished season has no playoff results at all
            scores = (24, 21) if done else (None, None)
            games_rows.append(
                {"game_id": f"{season}_POST_{gt}", "season": season, "season_type": "POST",
                 "game_type": gt, "week": week, "home_team": TEAMS[2], "away_team": TEAMS[3],
                 "home_score": scores[0], "away_score": scores[1]}
            )  # fmt: skip
    _bulk(session, Game, games_rows)
    session.flush()


def build_league_once(engine: Engine) -> None:
    with Session(engine) as s:
        build_league(s)
        s.commit()
