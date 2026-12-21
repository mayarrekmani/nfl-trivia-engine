"""Connections: four players, four possible links, exactly one of them true of all four.

Only players whose whole career is in the data are used, so a link that reads false really is.
A wrong option holds for at most one of the four on easy, two on medium, and as many as
possible (never all four) above that.
"""

import random
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.models import GameSession, Question
from app.engine import rounds
from app.nfl import grid, tiers
from app.nfl.data import FIRST_SEASON, info
from app.nfl.generation import NoValidCombination

NEAR = {"easy": 1, "medium": 2, "hard": 3, "expert": 3}  # players a wrong option may hold for


def memberships(db: Session, cutoff: int, ids: list[str]) -> dict[str, set[str]]:
    """The grid's criteria, plus the draft class."""
    out = grid.memberships(db, cutoff, ids)
    for pid, year in db.execute(
        text("SELECT player_id, draft_year FROM player_bio WHERE player_id = ANY(:ids)"),
        {"ids": ids},
    ):
        if year and pid in out:
            out[pid].add(f"class:{year}")
    return out


def labels(db: Session, keys: set[str]) -> dict[str, str]:
    out = {f"{c.kind}:{c.value}": c.label for c in grid.criteria(db)}
    for key in keys - set(out):
        kind, value = key.split(":", 1)
        out[key] = f"Drafted in {value}" if kind == "class" else f"Went to {value}"
    return out


def _wrong_options(
    wrong: list[str],
    held: dict[str, int],
    names: dict[str, str],
    key: str,
    difficulty: str,
    rng: random.Random,
) -> list[str]:
    """Three labels. One shares the answer's kind, so the kind alone gives nothing away."""
    by_kind: dict[str, list[str]] = {}
    for k in rng.sample(wrong, len(wrong)):
        by_kind.setdefault(k.split(":")[0], []).append(k)
    if difficulty in ("hard", "expert"):  # near misses first; ties stay shuffled
        for keys in by_kind.values():
            keys.sort(key=lambda k: -held[k])
    chosen: list[str] = []
    kind = key.split(":")[0]
    while by_kind and len(chosen) < 3:
        if kind not in by_kind:
            kind = rng.choice(sorted(by_kind))
        label = names[by_kind[kind].pop(0)]
        if not by_kind[kind]:
            del by_kind[kind]
        if label not in chosen:
            chosen.append(label)
            kind = ""  # the next one from any kind
    return chosen


def build(db: Session, cutoff: int, difficulty: str, rng: random.Random) -> dict[str, Any]:
    for d in tiers.chain(difficulty):
        try:
            return _build(db, cutoff, difficulty, rng, tiers.pool(db, d))
        except NoValidCombination:
            if d == tiers.chain(difficulty)[-1]:
                raise
    raise NoValidCombination


def _build(
    db: Session, cutoff: int, difficulty: str, rng: random.Random, famous: list[str] | None
) -> dict[str, Any]:
    people = {
        r["player_id"]: r
        for r in db.execute(
            text(
                "SELECT p.player_id, p.display_name, p.headshot_url, SUM(s.games) AS games "
                "FROM players p JOIN player_bio b ON b.player_id = p.player_id "
                "JOIN player_season_stats s ON s.player_id = p.player_id "
                "WHERE p.headshot_url IS NOT NULL AND b.rookie_season >= :first "
                "AND (CAST(:pool AS text[]) IS NULL OR p.player_id = ANY(:pool)) "
                "AND s.season <= :c GROUP BY p.player_id ORDER BY p.player_id"
            ),
            {"first": FIRST_SEASON, "c": cutoff, "pool": famous},
        ).mappings()
    }
    member = memberships(db, cutoff, list(people))
    holders: dict[str, list[str]] = {}
    for pid in sorted(member):
        for key in member[pid]:
            holders.setdefault(key, []).append(pid)
    by_kind: dict[str, list[str]] = {}
    for key in sorted(holders):
        if len(holders[key]) >= 4:
            by_kind.setdefault(key.split(":")[0], []).append(key)
    if not by_kind:
        raise NoValidCombination
    names = labels(db, set(holders))
    for _ in range(20):
        key = rng.choice(by_kind[rng.choice(sorted(by_kind))])  # a kind first, then a value
        pool = holders[key]
        if difficulty in ("easy", "expert"):  # the best-known or the least-known half
            ranked = sorted(pool, key=lambda i: people[i]["games"], reverse=difficulty == "easy")
            pool = ranked[: max(4, len(ranked) // 2)]
        four = rng.sample(pool, 4)
        held = {k: sum(k in member[i] for i in four) for k in sorted(holders)}
        wrong = [k for k, n in held.items() if n <= NEAR[difficulty] and names[k] != names[key]]
        chosen = _wrong_options(wrong, held, names, key, difficulty, rng)
        if len(chosen) == 3:
            options = [*chosen, names[key]]
            rng.shuffle(options)
            return {
                "ids": four,
                "players": [
                    {"name": people[i]["display_name"], "headshot_url": people[i]["headshot_url"]}
                    for i in four
                ],
                "options": options,
                "connection": names[key],
                "cutoff": cutoff,
            }
    raise NoValidCombination


def new_round(
    db: Session,
    session: GameSession,
    difficulty: str,
    built: dict[str, Any] | None = None,
    extra: dict[str, Any] | None = None,
) -> Question:
    built = built or build(db, info(db).cutoff, difficulty, random.Random())
    payload = {
        "public": {
            "mode": "connections",
            "difficulty": difficulty,
            "round_type": "single",
            "prompt": "What connects these four players?",
            "rules_text": f"One guess. Careers through {built['cutoff']}.",
            "players": built["players"],
            "options": built["options"],
        },
        "connection": built["connection"],
        "round": {"max_attempts": 1, "ends_on_correct": True},
    } | (extra or {})
    return rounds.new_question(
        db, session, "connections", payload, {"cutoff": built["cutoff"]}, "single", 0
    )
