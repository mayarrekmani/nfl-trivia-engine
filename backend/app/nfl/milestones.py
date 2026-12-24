"""Single-season milestones: a player who reached a round number in any one season.

Single-game milestones, franchise records and Super Bowl participation are blocked: the database
holds season totals only (docs/phase3-decisions.md).
"""

import logging
import random
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import GameSession, Question
from app.engine import rounds
from app.engine import tuning as tune
from app.nfl import eligibility as el
from app.nfl import tiers
from app.nfl.categories import CATEGORIES, available
from app.nfl.data import info
from app.nfl.generation import NoValidCombination, provenance, recent

# category -> the season total asked for, easy to expert
MILESTONES = {
    "passing_yards": (3500, 4000, 4500, 5000),
    "passing_tds": (25, 30, 35, 40),
    "rushing_yards": (1000, 1250, 1500, 1800),
    "rushing_tds": (8, 10, 12, 16),
    "receptions": (80, 90, 100, 120),
    "receiving_yards": (1000, 1250, 1500, 1700),
    "receiving_tds": (8, 10, 12, 15),
    "def_sacks": (8, 10, 15, 18),
    "def_interceptions": (5, 6, 8, 9),
}
TIERS = ("easy", "medium", "hard", "expert")
log = logging.getLogger(__name__)


def new_round(db: Session, session: GameSession, difficulty: str) -> Question:
    ctx = info(db)
    st = {"include_postseason": False, "season_range": [1999, ctx.cutoff]}
    wanted = TIERS.index(difficulty)
    famous = tiers.pool(db, difficulty)
    need = tune.FAMOUS_MIN.get(difficulty, 0)
    cats = [c for c in MILESTONES if c in available()]
    random.shuffle(cats)
    asked = recent(db, session)[0]  # their answers have been revealed (R23)
    # the asked tier first, then easier lines; a repeat only when there is nothing else
    lines = [(tier, cat) for tier in range(wanted, -1, -1) for cat in cats]
    lines.sort(key=lambda x: ("milestone", x[1], MILESTONES[x[1]][x[0]]) in asked)
    for tier, cat in lines:
        threshold = MILESTONES[cat][tier]
        rules: el.Rules = {
            "category": cat, "scope": "any_season", "season": None,
            "season_range": st["season_range"], "types": ["REG"], "team": None,
            "positions": list(CATEGORIES[cat].positions), "threshold": threshold,
            "exclude_player_id": None,
        }  # fmt: skip
        if (n := el.count(db, rules)) and el.famous(db, rules, famous) >= need:
            break
    else:
        raise NoValidCombination
    log.info("milestone %s %s %s: %d answers", TIERS[tier], cat, threshold, n)
    unit = CATEGORIES[cat].label.lower()
    who = " or ".join(rules["positions"]) if len(rules["positions"]) < 3 else "player"
    prov = provenance(ctx, st, cat, rules)
    public: dict[str, Any] = {
        "mode": "milestone",
        "difficulty": TIERS[tier],
        "round_type": "single",
        "prompt": f"Name a {who} with at least {threshold:,} {unit} in a single season.",
        "rules_text": f"Any one regular season, 1999 to {ctx.cutoff}. Statistics from nflverse.",
        "stat_category": cat,
        "scope": "season",
        "threshold": threshold,
        "eligible_count": n,
        "season_cutoff": ctx.cutoff,
        "provenance": prov,
    }
    payload = {
        "public": public,
        "rules": rules,
        "signature": ["milestone", cat, threshold],
        "round": {"round_type": "single", "max_attempts": 3, "ends_on_correct": True},
    }
    return rounds.new_question(db, session, "milestone", payload, prov, "single", 0)
