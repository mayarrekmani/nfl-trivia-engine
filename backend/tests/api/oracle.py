"""Independent eligibility oracle: reads season and history rows only, imports no app logic."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import Engine, text

STAT_COLUMNS = [
    "passing_tds", "passing_yards", "passing_interceptions", "rushing_tds", "rushing_yards",
    "receptions", "receiving_tds", "receiving_yards", "def_sacks", "def_interceptions",
    "def_tackles", "def_fumbles_forced",
]  # fmt: skip


def groups_for(category: str) -> set[str]:
    """Position groups per docs/api.md: the compatibility rule written out again."""
    if category.startswith("passing"):
        return {"QB"}
    if category.startswith("rushing"):
        return {"QB", "RB", "WR"}
    if category.startswith("receiv") or category == "receptions":
        return {"RB", "WR", "TE"}
    if category == "def_sacks":
        return {"DL", "LB"}
    if category == "def_interceptions":
        return {"DB", "LB"}
    if category in ("def_tackles", "def_fumbles_forced"):
        return {"DL", "LB", "DB"}
    raise AssertionError(f"unknown category key {category!r}")


def tid(team: Any) -> str:
    """The contract: team is an object with team_id (or null)."""
    return team["team_id"]


@dataclass
class League:
    players: dict[str, dict[str, Any]]
    by_name: dict[str, list[str]]
    stats: dict[tuple[str, int, str], dict[str, Decimal]]  # (player, season, type) -> col -> value
    history: set[tuple[str, str, int, str]]  # (player, team, season, type)
    head: dict[str, str]  # headshot_url -> player_id
    _idx: dict[str, Any]
    aliases: dict[str, list[str]]

    @classmethod
    def load(cls, engine: Engine) -> League:
        with engine.connect() as c:
            prow = c.execute(text("SELECT * FROM players")).mappings().all()
            srow = c.execute(text("SELECT * FROM player_season_stats")).mappings().all()
            arow = c.execute(text("SELECT player_id, alias FROM player_aliases")).all()
            hrow = c.execute(text("SELECT * FROM player_team_history")).mappings().all()
        players = {r["player_id"]: dict(r) for r in prow}
        by_name: dict[str, list[str]] = defaultdict(list)
        for r in prow:
            by_name[r["display_name"]].append(r["player_id"])
        stats: dict[tuple[str, int, str], dict[str, Decimal]] = defaultdict(
            lambda: dict.fromkeys(STAT_COLUMNS, Decimal(0))
        )
        for r in srow:
            d = stats[(r["player_id"], r["season"], r["season_type"])]
            for col in STAT_COLUMNS:
                d[col] += Decimal(r[col] or 0)
        history = {(r["player_id"], r["team_id"], r["season"], r["season_type"]) for r in hrow}
        head = {r["headshot_url"]: r["player_id"] for r in prow if r["headshot_url"]}
        aliases: dict[str, list[str]] = defaultdict(list)
        for pid, alias in arow:
            aliases[pid].append(alias)
        by_player: dict[str, Any] = defaultdict(list)
        for (p, s, t), d in stats.items():
            by_player[p].append((s, t, d))
        return cls(players, dict(by_name), dict(stats), history, head, dict(by_player), aliases)

    def value(
        self, pid: str, cat: str, lo: int, hi: int, post: bool, season: int | None = None
    ) -> Decimal:
        types = ("REG", "POST") if post else ("REG",)
        return sum(
            (
                d[cat]
                for s, t, d in self._idx.get(pid, [])
                if lo <= s <= hi and t in types and season in (None, s)
            ),
            Decimal(0),
        )

    def played_for(self, pid: str, team: str, lo: int, hi: int, post: bool) -> bool:
        types = ("REG", "POST") if post else ("REG",)
        return any((pid, team, s, t) in self.history for s in range(lo, hi + 1) for t in types)

    def values(self, ch: dict[str, Any]) -> dict[str, Decimal]:
        """Every compatible player's value in the challenge's scope (before threshold/team)."""
        lo, hi = ch["season_range"]
        post = ch["include_postseason"]
        season = ch["season"] if ch["scope"] == "season" else None
        groups = groups_for(ch["stat_category"])
        if ch.get("position"):
            groups &= {ch["position"]}
        return {
            pid: self.value(pid, ch["stat_category"], lo, hi, post, season)
            for pid, p in self.players.items()
            if p["position_group"] in groups
        }

    def eligible(self, ch: dict[str, Any]) -> dict[str, Decimal]:
        lo, hi = ch["season_range"]
        post = ch["include_postseason"]
        ref = ch.get("reference_player")
        first, last = (ch["season"], ch["season"]) if ch["scope"] == "season" else (lo, hi)
        out = {}
        for pid, v in self.values(ch).items():
            if v < Decimal(str(ch["threshold"])) or v <= 0:
                continue
            if ch["team"] and not self.played_for(pid, tid(ch["team"]), first, last, post):
                continue
            if ref and pid == ref["player_id"]:  # by ID: a namesake with the same value counts
                continue
            out[pid] = v
        return out

    def percentile(self, ch: dict[str, Any]) -> float:
        """Share of players with a positive value (same scope) that sit below the threshold."""
        vals = [v for v in self.values(ch).values() if v > 0]
        t = Decimal(str(ch["threshold"]))
        return 100.0 * sum(1 for v in vals if v < t) / len(vals)

    def target(self, ch: dict[str, Any]) -> dict[str, Any]:
        return self.players[self.head[ch["headshot_url"]]]

    def best_percentile(self, pid: str, cutoff: int) -> float:
        """Best career (REG, through cutoff) percentile within the position group."""
        group = self.players[pid]["position_group"]
        peers = [q for q, p in self.players.items() if p["position_group"] == group]
        best = 0.0
        for cat in STAT_COLUMNS:
            if group not in groups_for(cat):
                continue
            vals = {q: self.value(q, cat, 1999, cutoff, False) for q in peers}
            pos = [v for v in vals.values() if v > 0]
            if vals[pid] > 0:
                best = max(best, 100.0 * sum(1 for v in pos if v <= vals[pid]) / len(pos))
        return best
