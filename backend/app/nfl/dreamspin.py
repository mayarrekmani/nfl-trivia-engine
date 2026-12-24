"""Dream Team spin draft: a constraint is spun before every pick.

The best possible score is the best way to take one different player from each spun constraint
and put each in a different slot.
"""

import heapq
import itertools
import random
from typing import Any

from sqlalchemy.orm import Session

from app.nfl import dreamteam as dt
from app.nfl import tiers, wheel
from app.nfl.data import info

PACKS = tuple(wheel.PACKS)
MIN_WEDGES, MAX_WEDGES, MIXED_EACH = 8, 12, 3
RESPINS = 2
GRADES = ((97, "A+"), (90, "A"), (80, "B"), (65, "C"), (50, "D"), (0, "F"))


def grade(percent: float) -> str:
    return next(g for floor, g in GRADES if percent >= floor)


def daily_queue(db: Session, seed: int) -> list[str]:
    """Today's teams in spin order. A team has players for every slot, so none can be impossible."""
    teams = wheel.values(db, "team", [])
    order = random.Random(seed).sample(teams, len(teams))
    return (order * len(dt.SLOTS))[: len(dt.SLOTS) + RESPINS]


def constraint(db: Session, kind: str, value: str) -> dict[str, Any]:
    cutoff = info(db).cutoff
    return {"type": kind, "value": value, "label": wheel.label(db, kind, value), "cutoff": cutoff}


def _face(db: Session, target: tuple[str, str], others: list[tuple[str, str]]) -> dict[str, Any]:
    """The wheel as it will be drawn: the outcome among other playable wedges, never fewer than
    MIN_WEDGES (a short list is repeated)."""
    shown = [target, *random.sample(others, min(MAX_WEDGES - 1, len(others)))]
    if len(shown) < MIN_WEDGES:
        shown = (shown * MIN_WEDGES)[:MIN_WEDGES]
    random.shuffle(shown)
    return {"wedges": [wheel.wedge(db, *c) for c in shown], "landed": shown.index(target)}


def team_wheel(db: Session, team: str) -> dict[str, Any]:
    """Today's draft has a fixed order; its wheel only shows it."""
    others = [("team", v) for v in wheel.values(db, "team", []) if v != team]
    return _face(db, ("team", team), others)


def slot_wheel(slot: str) -> dict[str, Any]:
    """The position wheel of a double spin: every slot, landing on the one the server chose."""
    wedges = [
        {"tag": "POS", "group": "position", "label": s, "full": f"The {s} slot"} for s in dt.SLOTS
    ]
    return {"wedges": wedges, "landed": list(dt.SLOTS).index(slot)}


def spin(
    db: Session,
    pack: str,
    open_slots: list[str],
    used: set[str],
    spent: list[str],
    difficulty: str = "medium",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """(constraint, wheel). The server picks the outcome first, among constraints under which
    some open slot has an unused eligible player; `spent` holds "type:value" keys.

    A value repeats only when the pack has run out.
    """
    cutoff = info(db).cutoff
    rows = dt.roster(db, cutoff)
    famous = tiers.pool(db, difficulty) if difficulty == "easy" else None
    groups = {g for s in open_slots for g in dt.SLOTS[s]}
    free = [p for p in rows if p.player_id not in used and p.group in groups]
    cands: list[tuple[str, str]] = []
    for kind in wheel.PACKS[pack]:
        values = wheel.values(db, kind, rows, difficulty)
        if pack == "mixed":  # a few of each, so one large pack does not crowd the wheel
            values = random.sample(values, len(values))
        found = [(kind, v) for v in values if any(wheel.matches(p, kind, v) for p in free)]
        cands += found[:MIXED_EACH] if pack == "mixed" else found
    if not cands:
        raise dt.NoValidConstraint
    fresh = [c for c in cands if ":".join(c) not in spent]
    # the value just played comes last: better the same again than a draft that cannot finish
    pick = fresh or [c for c in cands if not spent or ":".join(c) != spent[-1]] or cands
    target = random.choice(pick)
    if famous is not None:  # a thin pool of famous players still beats no spin
        # tried in random order and stopped at the first, so easy spins stay quick
        target = next(
            (c for c in random.sample(pick, len(pick))
             if dt.well_known(dt.among(rows, *c), famous, open_slots, used)),
            target,
        )  # fmt: skip
    return constraint(db, *target), _face(db, target, [c for c in cands if c != target])


Lineup = list[tuple[str, dt.Candidate]]


ORDER = sorted(dt.SLOTS, key=lambda s: s == "FLEX")  # FLEX is filled from what is left


def _fill(
    ranked: dict[str, list[dt.Candidate]], slots: list[str], banned: set[str]
) -> Lineup | None:
    """Different players for these slots from one constraint; greedy is exact here."""
    used, out = set(banned), []
    for slot in slots:
        c = next((c for c in ranked[slot] if c.player_id not in used), None)
        if c is None:
            return None
        used.add(c.player_id)
        out.append((slot, c))
    return out


def best(pools: list[dict[str, dt.Candidate]]) -> Lineup:
    """(slot, player) with the largest total: one player per spin, no slot or player twice.

    Spins of the same constraint are one group that may fill that many slots. Exact: solve each
    set of groups ignoring that a player may be in two of them, and where one was used twice, try
    again with them left in only one group, best bound first.
    """
    groups: dict[frozenset[str], tuple[dict[str, dt.Candidate], int]] = {}
    for p in pools:
        key = frozenset(p)
        groups[key] = (p, groups.get(key, (p, 0))[1] + 1)
    ranked = [
        {
            s: sorted(
                (c for c in p.values() if c.group in g), key=lambda c: (-c.value, c.player_id)
            )
            for s, g in dt.SLOTS.items()
        }
        for p, _ in groups.values()
    ]
    counts = [n for _, n in groups.values()]
    masks = {
        m: [s for s in ORDER if m >> list(dt.SLOTS).index(s) & 1] for m in range(1 << len(dt.SLOTS))
    }

    def relaxed(banned: frozenset[tuple[int, str]]) -> tuple[float, Lineup]:
        states: dict[int, tuple[float, Lineup]] = {0: (0.0, [])}
        for i, (slots_of, n) in enumerate(zip(ranked, counts, strict=True)):
            out = {pid for g, pid in banned if g == i}
            options = []
            for m, slots in masks.items():
                if 0 < len(slots) <= n and (got := _fill(slots_of, slots, out)) is not None:
                    options.append((m, sum(c.value for _, c in got), got))
            after = dict(states)  # a group may also stay unused
            for mask, (total, chosen) in states.items():
                for m, value, got in options:
                    if mask & m:
                        continue
                    if mask | m not in after or total + value > after[mask | m][0]:
                        after[mask | m] = (total + value, chosen + got)
            states = after
        return max(states.values(), key=lambda x: x[0])

    order = itertools.count()
    seen: set[frozenset[tuple[int, str]]] = set()
    queue: list[tuple[float, int, frozenset[tuple[int, str]], Lineup]] = []

    def push(banned: frozenset[tuple[int, str]]) -> None:
        if banned not in seen:
            seen.add(banned)
            value, chosen = relaxed(banned)
            heapq.heappush(queue, (-value, next(order), banned, chosen))

    push(frozenset())
    keys = list(groups)
    while True:
        _, _, banned, chosen = heapq.heappop(queue)
        ids = [c.player_id for _, c in chosen]
        twice = next((p for p in ids if ids.count(p) > 1), None)
        if twice is None:
            return chosen
        holders = [i for i, k in enumerate(keys) if twice in k and (i, twice) not in banned]
        for keep in holders:  # only one of these groups may still offer them
            push(banned | {(i, twice) for i in holders if i != keep})


def best_fixed(spins: list[tuple[str, dict[str, dt.Candidate]]]) -> Lineup:
    """Double spin: each (slot, rule pool) takes its own slot, no player twice. Exact: give every
    spin its best player, and where one was taken twice, try again with them barred from all but
    one of those spins, best total first."""
    ranked = [
        sorted(
            (c for c in pool.values() if c.group in dt.SLOTS[slot]),
            key=lambda c: (-c.value, c.player_id),
        )
        for slot, pool in spins
    ]
    order = itertools.count()
    seen: set[frozenset[tuple[int, str]]] = set()
    queue: list[tuple[float, int, frozenset[tuple[int, str]], list[dt.Candidate | None]]] = []

    def push(banned: frozenset[tuple[int, str]]) -> None:
        if banned not in seen:
            seen.add(banned)
            got = [
                next((c for c in r if (i, c.player_id) not in banned), None)
                for i, r in enumerate(ranked)
            ]
            total = sum(c.value for c in got if c)
            heapq.heappush(queue, (-total, next(order), banned, got))

    push(frozenset())
    while True:
        _, _, banned, got = heapq.heappop(queue)
        ids = [c.player_id for c in got if c]
        twice = next((p for p in ids if ids.count(p) > 1), None)
        if twice is None:
            return [(slot, c) for (slot, _), c in zip(spins, got, strict=True) if c]
        holders = [i for i, c in enumerate(got) if c and c.player_id == twice]
        for keep in holders:
            push(banned | {(i, twice) for i in holders if i != keep})
