"""Lineups, generated opponents and the match itself (Phase 6). Server only: seeds never leave it.

A lineup is {slot: {card_id, player_id, name, position, rating, level, rarity}}; an empty slot is
missing. It is stored with the game, so later upgrades do not change a game already started.
"""

import random
from collections.abc import Iterable, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory, PlayerProgress
from app.engine import match
from app.engine import tuning as t
from app.nfl import positions
from app.nfl.dreamteam import SLOTS
from app.nfl.upgrades import shown

Lineup = dict[str, dict[str, Any]]
ORDER = list(t.SQUAD_WEIGHTS)
# heaviest slot first; TE before FLEX, so FLEX takes what is left
FILL = sorted(ORDER, key=lambda s: (-t.SQUAD_WEIGHTS[s], s == "FLEX"))


def _entry(c: Any, level: int = 0) -> dict[str, Any]:
    return {
        "card_id": c.card_id, "player_id": c.player_id, "name": c.display_name,
        "position": c.position, "rarity": c.rarity, "level": level,
        "rating": shown(c.overall_rating, level),
        "stats": (getattr(c, "inputs", None) or {}).get("stats"),
    }  # fmt: skip


def ratings(lineup: Lineup) -> dict[str, float]:
    return {slot: c["rating"] for slot, c in lineup.items()}


def power(lineup: Lineup) -> float:
    return round(match.power(ratings(lineup), t.SQUAD_WEIGHTS), 1)


def strength(card: dict[str, Any]) -> float:
    """What a card brings to a season matchup: its rating, leaned by the five stats that matter at
    its position. A card from before the stats (no reload yet) is its rating."""
    group = positions.group(card["position"]) or ""
    stats, mix = card.get("stats"), t.STAT_MIX.get("DEF" if group in SLOTS["DEF"] else group)
    if not stats or not mix:
        return float(card["rating"])
    leaned = sum(w * stats[k] for k, w in mix.items())
    return float((1 - t.STAT_SHARE) * card["rating"] + t.STAT_SHARE * leaned)


def odds(mine: Lineup, theirs: Lineup) -> float:
    a, b = ({s: strength(c) for s, c in side.items()} for side in (mine, theirs))
    return match.chance(
        match.power(a, t.SQUAD_WEIGHTS), match.power(b, t.SQUAD_WEIGHTS), t.GAME_CURVE
    )


CLUTCH = (
    "Fourth and goal with the game on the line",
    "A long field goal to take the lead",
    "Third and long on the final drive",
    "A two-point try to settle it",
    "One stop needed to get the ball back",
)


def moments(seed: str, mine: Lineup, theirs: Lineup) -> list[str]:
    """The key moments of a close game, known before it is played. It never says who wins."""
    gap = abs(odds(mine, theirs) - 0.5)
    if gap > t.CLUTCH_CLOSE:
        return []
    return random.Random(f"{seed}:clutch").sample(CLUTCH, 2 if gap <= t.CLUTCH_TIGHT else 1)


def _owned(db: Session, pid: Any) -> list[tuple[Card, int]]:
    q = (
        select(Card, CardInventory.level)
        .join(CardInventory, CardInventory.card_id == Card.card_id)
        .where(CardInventory.progress_id == pid)
    )
    return [(c, level) for c, level in db.execute(q)]


def lineup(db: Session, row: PlayerProgress) -> Lineup:
    """The saved squad as it stands now."""
    saved = row.state.get("squad") or {}
    mine = {c.card_id: (c, level) for c, level in _owned(db, row.id)}
    return {s: _entry(*mine[saved[s]]) for s in ORDER if saved.get(s) in mine}


def best(db: Session, row: PlayerProgress) -> dict[str, str | None]:
    """The owned cards with the highest shown rating per slot, one player once."""
    mine = sorted(
        _owned(db, row.id), key=lambda x: (-shown(x[0].overall_rating, x[1]), x[0].card_id)
    )
    out: dict[str, str | None] = dict.fromkeys(ORDER)
    used: set[str] = set()
    for slot in FILL:
        for c, _ in mine:
            if c.player_id not in used and positions.group(c.position) in SLOTS[slot]:
                out[slot] = c.card_id
                used.add(c.player_id)
                break
    return out


def season_target(game: int, difficulty: str) -> float:
    """Games 1-17 are the regular season, 18-21 the playoff rounds."""
    first, step = t.SEASON_TARGET
    base = t.PLAYOFF_TARGETS[game - 18] if game > 17 else first + step * (game - 1)
    return _clamp(base + t.OPPONENT_OFFSET[difficulty])


def stage_target(stage: int, difficulty: str) -> float:
    first, step = t.LADDER_TARGET
    boss = t.BOSS_EXTRA if stage % t.BOSS_EVERY == 0 else 0
    return _clamp(first + step * (stage - 1) + boss + t.OPPONENT_OFFSET[difficulty])


def _clamp(x: float) -> float:
    low, high = t.TARGET_RANGE
    return round(min(high, max(low, x)), 2)


FLAVOR = (
    "They win in the trenches and on the scoreboard.",
    "A patient team that waits for one mistake.",
    "Fast starters. Weather the first quarter.",
    "Their defense travels well.",
    "Big-play hunters with nothing to lose.",
    "Disciplined, quiet and hard to surprise.",
)


def opponent(
    pool: Sequence[Any], seed: int | str, target: float, name: str, exclude: Iterable[str] = ()
) -> dict[str, Any]:
    """Eight catalogue cards whose weighted rating is near `target`; same seed, same team."""
    rng = random.Random(seed)
    banned = set(exclude)
    by_slot = {
        slot: sorted(
            (c for c in pool if positions.group(c.position) in SLOTS[slot]),
            key=lambda c: (c.overall_rating, c.card_id),
        )
        for slot in ORDER
    }
    picked: dict[str, Any] = {}
    players: set[str] = set()
    left, weight = target, 1.0
    for slot in FILL:
        # aim at what the slots still open must average, so earlier misses are made up
        want = left / weight + rng.uniform(-2, 2)
        free = [c for c in by_slot[slot] if c.card_id not in banned and c.player_id not in players]
        if not free:
            continue
        near = sorted(free, key=lambda c: (abs(c.overall_rating - want), c.card_id))[:5]
        c = rng.choice(near)
        picked[slot] = _entry(c)
        players.add(c.player_id)
        left -= t.SQUAD_WEIGHTS[slot] * c.overall_rating
        weight -= t.SQUAD_WEIGHTS[slot]
    slots = {s: picked[s] for s in ORDER if s in picked}
    return {"name": name, "flavor": rng.choice(FLAVOR), "slots": slots, "power": power(slots)}


# scores made of touchdowns (7) and field goals (3)
POINTS = (0, 3, 6, 7, 9, 10, 13, 14, 16, 17, 20, 21, 23, 24, 27, 28, 30, 31, 34, 35, 38, 41, 42, 45)
SCORERS = ("QB", "RB1", "RB2", "WR1", "WR2", "TE", "FLEX")
TOUCHDOWN = (
    "{who} finishes a long drive in the end zone",
    "{who} breaks free for a touchdown",
    "{who} finds the pylon",
    "{who} scores after a short field",
)
FIELD_GOAL = (
    "{who} moves the ball into range and the kick is good",
    "A stalled drive led by {who} ends in a field goal",
    "{who} sets up a field goal before the whistle",
)


def _recap(
    rng: random.Random, score: list[int], sides: tuple[Lineup, Lineup]
) -> list[dict[str, Any]]:
    """The scoring plays in order, built from templates, ending on the final score."""
    plays: list[tuple[int, int]] = []
    for side, points in enumerate(score):
        sevens = rng.choice([n for n in range(points // 7 + 1) if (points - 7 * n) % 3 == 0])
        plays += [(side, 7)] * sevens + [(side, 3)] * ((points - 7 * sevens) // 3)
    rng.shuffle(plays)
    out, running = [], [0, 0]
    for n, (side, worth) in enumerate(plays):
        running[side] += worth
        names = [sides[side][s]["name"] for s in SCORERS if s in sides[side]]
        who = rng.choice(names) if names else "The offense"
        out.append({
            "quarter": 1 + n * 4 // len(plays),
            "ours": side == 0,
            "kind": "touchdown" if worth == 7 else "field goal",
            "text": rng.choice(TOUCHDOWN if worth == 7 else FIELD_GOAL).format(who=who),
            "score": list(running),
        })  # fmt: skip
    return out


def play(seed: str, mine: Lineup, theirs: Lineup, clutch: bool = False) -> dict[str, Any]:
    """One whole game. `clutch` (a right answer at a key moment) only raises the line the same
    roll has to stay under, so it can turn a loss into a win and never the other way."""
    rng = random.Random(seed)
    them = match.power(ratings(theirs), t.SQUAD_WEIGHTS)
    keys = moments(seed, mine, theirs)
    bonus = t.CLUTCH_BONUS if clutch and keys else 0.0
    p = odds(mine, theirs) + bonus
    won = rng.random() < p
    loser = rng.choice(POINTS[:15])
    edge = p if won else 1 - p  # a favourite who wins, wins by more
    most = 8 + round(20 * edge)
    winner = rng.choice([x for x in POINTS if loser < x <= loser + most])
    score = [winner, loser] if won else [loser, winner]
    breakdown = []
    for slot in ORDER:
        w = t.SQUAD_WEIGHTS[slot]
        card, other = mine.get(slot), theirs.get(slot)
        ours = round(w * strength(card), 1) if card else 0.0
        foe = round(w * strength(other), 1) if other else 0.0
        breakdown.append({
            "slot": slot, "ours": ours, "theirs": foe,
            "boost": 0,
            "name": card["name"] if card else None,
            "their_name": other["name"] if other else None,
            "rating": card["rating"] if card else 0,
            "their_rating": other["rating"] if other else 0,
        })  # fmt: skip
    return {
        "won": won,
        "score": score,
        "chance": round(p, 3),
        "power": power(mine),
        "their_power": round(them, 1),
        "breakdown": breakdown,
        "clutch": {"moments": keys, "bonus": bonus},
        "recap": _recap(rng, score, (mine, theirs)),
    }


def duel(
    seed: str, slot: str, mine: dict[str, Any] | None, theirs: dict[str, Any] | None, boosted: bool
) -> bool:
    """One position matchup of a battle. An empty slot of yours always loses."""
    if mine is None:
        return False
    if theirs is None:
        return True
    base = mine["rating"]
    up = base * (1 + t.BATTLE_BOOST) if boosted else base
    return match.wins(
        f"{seed}:{slot}", match.boosted_chance(base, up, theirs["rating"], t.MATCHUP_CURVE)
    )
