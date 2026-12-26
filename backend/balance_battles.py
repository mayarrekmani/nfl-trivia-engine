"""Practice-battle win rates with the real rules on the committed catalogue (R958, docs/balance.md).

    python balance_battles.py [runs] [edge]    (no edge: the game's own rule)

Needs no database. The "sensible" player takes the highest number among the two offered stats.
"""

import json
import random
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from app.engine import tuning as t
from app.nfl import battles, matchup

Card = SimpleNamespace


def catalogue() -> list[Card]:
    path = Path(__file__).with_name("catalogue") / "cards.json"
    return [SimpleNamespace(**c) for c in json.loads(path.read_text(encoding="utf-8"))]


def five(pool: list[Card], seed: str, target: float, exclude: list[str]) -> list[battles.Entry]:
    eight = matchup.opponent(pool, seed, target, "", exclude)["slots"]
    return random.Random(f"{seed}:five").sample(list(eight.values()), t.HAND)


def fight(seed: str, mine: list, foe: list, sensible: bool, rounds_by_stat: Counter) -> str:
    rng = random.Random(f"{seed}:me")
    rounds: list[dict] = []
    left, theirs = list(mine), list(foe)
    for n in range(t.HAND):
        stats = battles.offered(seed, rounds)
        if sensible:
            card, stat = max(((c, s) for c in left for s in stats), key=lambda x: battles.value(*x))
        else:
            card, stat = rng.choice(left), rng.choice(stats)
        other = battles.pick(seed, n, stat, theirs)
        winner = battles.judge(stat, card, other)
        rounds.append({"stat": stat, "winner": winner})
        rounds_by_stat[stat, winner == "you"] += 1
        left.remove(card)
        theirs.remove(other)
    up, down = battles.score({"rounds": rounds})
    return "won" if up > down else "lost" if down > up else "draw"


def rates(
    pool: list[Card], mine_from: list[Card], runs: int, edge: float | None, sensible: bool
) -> tuple[dict[str, float], dict[str, float]]:
    rng = random.Random(f"balance:{len(mine_from)}:{sensible}")
    results: Counter = Counter()
    by_stat: Counter = Counter()
    for i in range(runs):
        hand = [matchup._entry(c) for c in rng.sample(mine_from, t.HAND)]
        if len({c["player_id"] for c in hand}) < t.HAND:
            continue
        ids = [c["card_id"] for c in hand]
        mine = battles.power(hand)
        target = battles.practice_target(mine) if edge is None else mine + edge
        foe = five(pool, f"foe{i}", target, ids)
        results[fight(f"run{i}", hand, foe, sensible, by_stat)] += 1
    total = sum(results.values())
    stat = {
        s: by_stat[s, True] / max(1, by_stat[s, True] + by_stat[s, False]) for s in t.BATTLE_STATS
    }
    return {k: results[k] / total for k in ("won", "draw", "lost")}, stat


def main() -> None:
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    edge = float(sys.argv[2]) if len(sys.argv) > 2 else None
    pool = sorted(catalogue(), key=lambda c: c.card_id)
    groups = {"all": pool} | {
        r: [c for c in pool if c.rarity == r] for r in sorted({c.rarity for c in pool})
    }
    print(f"cards {len(pool)}, runs {runs}, edge {'game rule' if edge is None else edge}")
    for name, cards in groups.items():
        if len(cards) < t.HAND:
            continue
        for sensible in (True, False):
            out, stat = rates(pool, cards, runs, edge, sensible)
            who = "sensible" if sensible else "random"
            line = " ".join(f"{k} {v:.0%}" for k, v in out.items())
            per = " ".join(f"{s} {v:.0%}" for s, v in stat.items())
            print(f"{name:10} {who:8} {line} | rounds won: {per}")


if __name__ == "__main__":
    main()
