"""Challenge generation for the three modes.

Statistical landmark steps (NFL-024): 1 category, 2 scope, 3 target (threshold), 4 team,
5 verify the eligible count, 6 redraw if too few, 7 store, 8 return. Redraws are bounded:
RANDOM_TRIES random draws, then a systematic search of at most SEARCH_CAP combinations, then
NoValidCombination.
A challenge below the tier's minimum is never returned.
"""

import math
import random
import time
from collections.abc import Iterator
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import GameSession, Player, Question, Team
from app.engine import rounds
from app.engine import tuning as tune
from app.nfl import eligibility as el
from app.nfl import players, tiers
from app.nfl.categories import (
    BANDS,
    CATEGORIES,
    DIFFICULTIES,
    ID_BANDS,
    MIN_ANSWERS,
    MIN_ANSWERS_M3,
    POSITION_GROUPS,
    available,
    friendly,
)
from app.nfl.data import DataInfo, info

VALIDATION_VERSION = "1"
RANDOM_TRIES = 12
SEARCH_CAP = 120
SEARCH_SECONDS = 1.5  # wall-clock bound so an impossible keep answers quickly
Settings = dict[str, Any]
Dist = list[tuple[str, int | float]]


class NoValidCombination(Exception):
    pass


def _at(dist: Dist, p: float) -> int | float:
    return dist[min(len(dist) - 1, int(p * (len(dist) - 1)))][1]


def recent(db: Session, session: GameSession) -> tuple[set[tuple[Any, ...]], list[str]]:
    """Signatures of the last 20 stat challenges and the last 50 target players."""
    rows = db.execute(
        text(
            "SELECT payload->'signature', payload->>'target_player_id' FROM questions "
            "WHERE session_id = :s ORDER BY created_at DESC LIMIT 50"
        ),
        {"s": session.id},
    ).all()
    sigs = [tuple(r[0]) for r in rows if r[0]]  # only stat challenges carry a signature
    return set(sigs[:20]), [r[1] for r in rows if r[1]]


def generate(
    db: Session, session: GameSession, st: Settings, keep: dict[str, Any], avoid: dict[str, Any]
) -> Question:
    ctx = info(db)
    want = keep.get("difficulty") or st["difficulty"]
    if want not in (*DIFFICULTIES, "random"):
        raise NoValidCombination
    levels = random.sample(DIFFICULTIES, 4) if want == "random" else [want]
    if want == "random" and avoid.get("difficulty"):  # filter before drawing
        levels = [t for t in levels if t != avoid["difficulty"]]
    mode = st["mode"]
    if mode != "player_identification":
        _check_keep(db, st, keep)
    sigs, recent_players = recent(db, session)
    cache: dict[tuple[Any, ...], Dist] = {}  # distributions do not depend on the tier
    deadline = time.monotonic() + SEARCH_SECONDS
    for tier in levels:  # random difficulty settles on the first tier that works
        try:
            if mode == "player_identification":
                pub, extra = _identify(db, st, ctx, tier, recent_players)
            elif mode == "statistical_roulette":
                pub, extra = _roulette(db, st, ctx, tier, keep, avoid, sigs, cache, deadline)
            else:
                pub, extra = _wheels(db, st, ctx, tier, keep, avoid, sigs, cache, deadline)
            break
        except NoValidCombination:
            if tier == levels[-1]:
                raise
    pub |= {"mode": mode, "difficulty": tier, "round_type": st["round_type"]}
    if tier == "easy" and mode == "player_identification" and settings.enabled("difficulty"):
        st = st | {"time_limit_seconds": max(st["time_limit_seconds"], tune.EASY_MIN_SECONDS)}
    pub["prompt"], pub["rules_text"] = _texts(pub, st, ctx)
    capped = st["round_type"] == "single" or mode == "player_identification"
    payload = {
        "public": pub,
        "settings": st,
        "round": {
            "round_type": st["round_type"],
            "time_limit": st["time_limit_seconds"],
            "max_attempts": 3 if capped else None,
            "ends_on_correct": capped,
        },
    } | extra
    if (
        mode == "player_identification"
        and st.get("progressive")
        and settings.enabled("progressive")
    ):
        payload["photo"] = True  # the public headshot_url is replaced by our own address
        payload["public"] = pub | {"headshot_url": None}
    return rounds.new_question(
        db, session, mode, payload, extra["provenance"], st["round_type"], st["time_limit_seconds"]
    )


def provenance(
    ctx: DataInfo, st: Settings, category: str | None, rules: dict[str, Any]
) -> dict[str, Any]:
    return {
        "source": "nflverse",
        "source_release": ctx.release,
        "source_updated_at": ctx.source_updated_at.isoformat() if ctx.source_updated_at else None,
        "imported_at": ctx.imported_at.isoformat() if ctx.imported_at else None,
        "season_cutoff": st["season_range"][1],
        "season_type": "REG+POST" if st["include_postseason"] else "REG",
        "stat_category": category,
        "validation_version": VALIDATION_VERSION,
        "rules": rules,
    }


def _identify(
    db: Session, st: Settings, ctx: DataInfo, tier: str, recent: list[str]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Players with a headshot ranked by best category percentile within their position group."""
    lo, hi = ID_BANDS[tier]
    famous = tiers.pool(db, tier)  # fame already ranks them, so no percentile band
    if famous is not None:
        lo, hi = 0.0, 1.0
    r0, r1 = st["season_range"]
    status = {"active": "AND p.active", "retired": "AND NOT p.active"}.get(st["player_status"], "")
    groups = sorted({g for c in available().values() for g in c.positions})
    random.shuffle(groups)  # one group per query keeps the window sorts small
    pid = None
    only = "AND p.player_id = ANY(:pool)" if famous is not None else ""
    for excl in ("WHERE b.player_id <> ALL(:recent)", ""):
        for g in groups:
            cats = [c for c in available().values() if g in c.positions]
            sums = ", ".join(f"SUM(s.{c.key}) AS {c.key}" for c in cats)
            ranks = " UNION ALL ".join(
                f"SELECT player_id, PERCENT_RANK() OVER (ORDER BY {c.key}) AS pr FROM t "
                f"WHERE {c.key} > 0"
                for c in cats
            )
            sql = f"""WITH t AS (
  SELECT p.player_id, {sums} FROM players p
  JOIN player_season_stats s ON s.player_id = p.player_id
  WHERE p.headshot_url IS NOT NULL AND p.position_group = :g {only}
    AND s.season BETWEEN :r0 AND :r1 AND s.season_type = 'REG' {status}
  GROUP BY p.player_id
), r AS ({ranks}), best AS (
  SELECT player_id FROM r GROUP BY player_id HAVING MAX(pr) >= :lo AND MAX(pr) <= :hi
) SELECT b.player_id FROM best b {excl} ORDER BY random() LIMIT 1"""
            params = {"g": g, "r0": r0, "r1": r1, "lo": lo, "hi": hi, "recent": recent,
                      "pool": famous}  # fmt: skip
            pid = db.scalar(text(sql), params)
            if pid:
                break
        if pid:
            break
    if not pid:
        raise NoValidCombination
    url = db.scalar(select(Player.headshot_url).where(Player.player_id == pid))
    rules = {"percentile_band": [lo, hi], "season_range": [r0, r1]}
    pub: dict[str, Any] = {"headshot_url": url}
    if tier == "easy" and famous is not None:
        pub["choices"] = _choices(db, pid, famous)
    return pub, {
        "target_player_id": pid,
        "provenance": provenance(ctx, st, None, rules),
    }


def _team(db: Session, team_id: str | None) -> dict[str, Any] | None:
    t = db.get(Team, team_id) if team_id else None
    return (
        {"team_id": t.team_id, "name": t.name, "nickname": t.nickname, "color": t.color,
         "color2": t.color2}
        if t
        else None
    )  # fmt: skip


def _rules(st: Settings, ctx: DataInfo, **kw: Any) -> el.Rules:
    base = {
        "scope": "career", "season": None, "season_range": st["season_range"],
        "types": ["REG", "POST"] if st["include_postseason"] else ["REG"], "team": None,
        "threshold": 0, "exclude_player_id": None,
    }  # fmt: skip
    return base | kw


def _stat_public(
    db: Session, rules: el.Rules, st: Settings, ctx: DataInfo, count: int
) -> dict[str, Any]:
    prov = provenance(ctx, st, rules["category"], rules)
    return {
        "stat_category": rules["category"],
        "scope": rules["scope"],
        "season": rules["season"],
        "threshold": rules["threshold"],
        "team": _team(db, rules["team"]),
        "position": rules["positions"][0] if len(rules["positions"]) == 1 else None,
        "reference_player": None,
        "eligible_count": count,
        "season_range": rules["season_range"],
        "season_cutoff": rules["season_range"][1],
        "include_postseason": st["include_postseason"],
        "provenance": prov,
    }


def _check_keep(db: Session, st: Settings, keep: dict[str, Any]) -> None:
    """Reject an impossible keep at once, before any search."""
    if keep.get("position") and keep["position"] not in POSITION_GROUPS:
        raise NoValidCombination
    if keep.get("category") and keep["category"] not in available():
        raise NoValidCombination
    if keep.get("player") and not players.resolve(db, None, str(keep["player"])):
        raise NoValidCombination
    if keep.get("team"):
        r0, r1 = st["season_range"]
        played = db.scalar(
            text(
                "SELECT EXISTS (SELECT 1 FROM player_team_history WHERE team_id = :t "
                "AND season BETWEEN :r0 AND :r1 AND season_type = ANY(:ty))"
            ),
            {"t": keep["team"], "r0": r0, "r1": r1, "ty": _types(st)},
        )
        if not played:
            raise NoValidCombination


def _types(st: Settings) -> list[str]:
    return ["REG", "POST"] if st["include_postseason"] else ["REG"]


def _seasons(st: Settings, ctx: DataInfo, keep: dict[str, Any]) -> list[int]:
    """The seasons a draw may use; a kept season must lie inside the range and the data (R27)."""
    r0, r1 = st["season_range"]
    seasons = [s for s in ctx.seasons if r0 <= s <= r1]
    if keep.get("season"):
        seasons = [keep["season"]] if keep["season"] in seasons else []
    if not seasons:
        raise NoValidCombination
    return seasons


def _search(draws: Iterator[tuple[bool, Any]], deadline: float) -> Iterator[tuple[bool, Any]]:
    """Cap the combinations tried (random draws first, then the systematic search) and the time.

    `deadline` is one monotonic time for the whole request, shared by every difficulty tier.
    """
    for n, d in enumerate(draws):
        if n >= RANDOM_TRIES + SEARCH_CAP or time.monotonic() > deadline:
            break
        yield d


def _roulette(
    db: Session,
    st: Settings,
    ctx: DataInfo,
    tier: str,
    keep: dict[str, Any],
    avoid: dict[str, Any],
    sigs: set[Any],
    cache: dict[tuple[Any, ...], Dist],
    deadline: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    lo, hi = BANDS[tier]
    need = MIN_ANSWERS[tier]
    famous = tiers.pool(db, tier)
    cats = [keep["category"]] if keep.get("category") else list(available())
    if any(c not in available() for c in cats):
        raise NoValidCombination
    cats = [c for c in cats if c != avoid.get("category")]
    # position has no place in a roulette challenge, so avoiding it changes nothing
    seasons = [s for s in _seasons(st, ctx, keep) if s != avoid.get("season")]
    if not cats or (keep.get("season") and not seasons):
        raise NoValidCombination
    scopes = ["career", "season"] if seasons and not keep.get("season") else ["season"]
    if not seasons:
        scopes = ["career"]
        seasons = [0]  # career scope has no season

    def draws() -> Iterator[tuple[bool, Any]]:
        for _ in range(RANDOM_TRIES):
            yield (
                True,
                (
                    random.choice(cats),
                    random.choice(scopes),
                    random.choice(seasons),
                    random.uniform(lo, hi),
                ),
            )
        for cat in random.sample(cats, len(cats)):
            combos = [] if "career" not in scopes else [("career", seasons[0])]
            if "season" in scopes:
                combos += [("season", s) for s in random.sample(seasons, min(4, len(seasons)))]
            for scope, season in combos:
                for p in (lo, (lo + hi) / 2, hi):
                    yield False, (cat, scope, season, p)

    for rand, (cat, scope, season, p) in _search(draws(), deadline):
        rules = _rules(
            st, ctx, category=cat, scope=scope, season=season if scope == "season" else None,
            positions=list(CATEGORIES[cat].positions),
        )  # fmt: skip
        key = (
            "m2",
            cat,
            scope,
            rules["season"],
            tuple(rules["season_range"]),
            tuple(rules["types"]),
        )
        if key not in cache:
            cache[key] = el.distribution(db, rules)
        if not cache[key]:
            continue
        rules["threshold"] = max(1, friendly(_at(cache[key], p)))
        team: str | None = keep.get("team")
        by_team: dict[str, int] | None = None
        if not team and st["randomize_team"]:
            by_team = el.count_by_team(db, rules)
            ok = [t for t, n in by_team.items() if n >= need and t != avoid.get("team")]
            if not ok:
                continue
            team = random.choice(ok)
        rules["team"] = team
        sig = (cat, scope, rules["season"], rules["threshold"], team, None)
        if rand and sig in sigs:
            continue
        if by_team is not None and team:
            n = by_team[team]
        elif team:
            n = el.count(db, rules)
        else:  # no team constraint: the distribution already holds every candidate
            n = sum(1 for _, v in cache[key] if v >= rules["threshold"])
        if n >= need and _famous_ok(db, rules, tier, famous):
            return _stat_public(db, rules, st, ctx, n), {
                "rules": rules,
                "eligible_count": n,
                "signature": list(sig),
                "provenance": provenance(ctx, st, cat, rules),
            }
    raise NoValidCombination


def _wheels(
    db: Session,
    st: Settings,
    ctx: DataInfo,
    tier: str,
    keep: dict[str, Any],
    avoid: dict[str, Any],
    sigs: set[Any],
    cache: dict[tuple[Any, ...], Dist],
    deadline: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    lo, hi = BANDS[tier]
    need = MIN_ANSWERS_M3[tier]
    famous = tiers.pool(db, tier)
    all_pos = sorted({g for c in available().values() for g in c.positions})
    poss = [keep["position"]] if keep.get("position") else all_pos
    cats = [keep["category"]] if keep.get("category") else list(available())
    poss = [g for g in poss if g != avoid.get("position")]
    cats = [c for c in cats if c != avoid.get("category")]
    seasons = [s for s in _seasons(st, ctx, keep) if s != avoid.get("season")]
    if not seasons:
        raise NoValidCombination
    kept: list[str] = []
    if keep.get("player"):  # a player_id only; names are never identity
        kept = players.resolve(db, None, str(keep["player"]))
        kp = db.get(Player, kept[0]) if kept else None
        if kp is None or (keep.get("position") and keep["position"] != kp.position_group):
            raise NoValidCombination
        poss = [kp.position_group or ""] if kp.position_group != avoid.get("position") else []
    pairs = [
        (g, c) for g in poss for c in cats if c in available() and g in CATEGORIES[c].positions
    ]
    if not pairs:
        raise NoValidCombination

    def draws() -> Iterator[tuple[bool, Any]]:
        for _ in range(RANDOM_TRIES):
            yield True, (*random.choice(pairs), random.choice(seasons))
        for g, c in random.sample(pairs, len(pairs)):
            for s in random.sample(seasons, min(4, len(seasons))):
                yield False, (g, c, s)

    tried: set[tuple[Any, ...]] = set()
    for rand, (pos, cat, season) in _search(draws(), deadline):
        rules = _rules(
            st, ctx, category=cat, scope="season", season=season, positions=[pos],
        )  # fmt: skip
        key = ("m3", pos, cat, season, tuple(rules["season_range"]), tuple(rules["types"]))
        if key not in cache:
            cache[key] = el.distribution(db, rules)
        dist = cache[key]
        if not dist:
            continue
        # rank bands, half-open, so every player belongs to exactly one tier (value ties split)
        top = len(dist) - 1
        i0 = math.ceil(lo * top)
        i1 = max(i0 + 1, top + 1 if hi >= 0.99 else math.ceil(hi * top))
        refs = [  # a kept player must fit; an avoided one never appears
            d
            for d in dist[i0:i1]
            if (famous is None or d[0] in famous)
            and (not kept or d[0] in kept)
            and d[0] != avoid.get("player")
        ]
        random.shuffle(refs)
        refs = [d for d in refs if (pos, cat, season, d[0]) not in tried][:6]
        for ref_id, value in refs:
            skipped_recent = False
            rules |= {"threshold": value, "exclude_player_id": ref_id}
            teams = _ref_teams(db, rules, ref_id)
            if keep.get("team"):
                teams = [keep["team"]] if keep["team"] in teams else []
            elif not st["randomize_team"]:
                teams = [None]
            else:
                teams = [t for t in teams if t != avoid.get("team")]
            # a kept player is the only candidate, so every team must get its turn
            for team in teams if kept else teams[:3]:
                rules["team"] = team
                sig = (cat, "season", season, value, team, ref_id)
                if rand and sig in sigs:
                    skipped_recent = True  # only avoided as far as the pool allows
                    continue
                n = el.count(db, rules)
                if n >= need and _famous_ok(db, rules, tier, famous):
                    name = db.scalar(select(Player.display_name).where(Player.player_id == ref_id))
                    pub = _stat_public(db, rules, st, ctx, n)
                    pub["reference_player"] = {"player_id": ref_id, "name": name, "value": value}
                    return pub, {
                        "rules": rules,
                        "eligible_count": n,
                        "signature": list(sig),
                        "provenance": provenance(ctx, st, cat, rules),
                    }
            if not skipped_recent:
                tried.add((pos, cat, season, ref_id))  # never re-check a judged reference
    raise NoValidCombination


def _famous_ok(db: Session, rules: el.Rules, tier: str, famous: list[str] | None) -> bool:
    """Enough well-known players among the answers (only judged when the tier has a pool)."""
    return el.famous(db, rules, famous) >= tune.FAMOUS_MIN.get(tier, 0)


def _ref_teams(db: Session, rules: el.Rules, player_id: str) -> list[Any]:
    r0, r1 = el.team_seasons(rules)
    rows = db.execute(
        text(
            "SELECT DISTINCT team_id FROM player_team_history WHERE player_id = :p "
            "AND season BETWEEN :r0 AND :r1 AND season_type = ANY(:t)"
        ),
        {"p": player_id, "r0": r0, "r1": r1, "t": rules["types"]},
    )
    teams = [r[0] for r in rows]
    random.shuffle(teams)
    return teams


def _texts(pub: dict[str, Any], st: Settings, ctx: DataInfo) -> tuple[str, str]:
    if pub["mode"] == "player_identification":
        return "Who is this player?", "Name the player. You have three attempts."
    cat = CATEGORIES[pub["stat_category"]]
    r0, r1 = pub["season_range"]
    unit = cat.label.lower()
    team = ""
    if pub["team"]:
        name = pub["team"]["name"]
        one = pub["scope"] == "season"  # el.team_seasons
        team = f" who played for the {name} " + ("that season" if one else "at any time")
    when = f"in the {pub['season']} season" if pub["scope"] == "season" else f"from {r0} to {r1}"
    ref = pub["reference_player"]
    if ref:
        prompt = (
            f"Name another {pub['position']} with at least as many {unit} as {ref['name']} "
            f"({ref['value']:,}) {when}{team}."
        )
    else:
        who = " or ".join(cat.positions) if len(cat.positions) < 3 else "player"
        if pub["threshold"] == 1:
            unit = unit.removesuffix("s")
        prompt = f"Name a {who} with at least {pub['threshold']:,} {unit} {when}{team}."
    rules = [
        "Regular season and postseason are counted."
        if pub["include_postseason"]
        else "Regular season only.",
        f"Seasons {r0} to {r1}.",
    ]
    if pub["team"]:
        rules.append(
            f"Players count if they played for the {name} in {pub['season']}; "
            "the season total includes games for other teams that year."
            if one
            else f"Players count if they played for the {name} in any season from {r0} to {r1}; "
            "the statistic may come from any team."
        )
    if ref:
        rules.append(f"{ref['name']} is excluded.")
    rules.append("Statistics from nflverse.")
    if r1 > ctx.cutoff:
        rules.append(f"Season {r1} is in progress and its totals change.")
    return prompt, " ".join(rules)


def _choices(db: Session, pid: str, famous: list[str]) -> list[str]:
    """Easy photo round: the answer and three famous players of the same position, shuffled."""
    me = db.get_one(Player, pid)
    others = db.execute(
        select(Player.display_name)
        .where(
            Player.player_id.in_(famous),
            Player.position_group == me.position_group,
            Player.player_id != pid,
            Player.display_name != me.display_name,
        )
        .order_by(func.random())
        .limit(4 * tune.EASY_CHOICES)
    ).scalars()
    names = list(dict.fromkeys(others))[: tune.EASY_CHOICES - 1]  # one entry per name
    if len(names) < tune.EASY_CHOICES - 1:
        raise NoValidCombination
    options = [me.display_name, *names]
    random.shuffle(options)
    return options
