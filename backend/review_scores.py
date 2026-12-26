"""python -m review_scores: recent scored runs that look odd, for a person to look at.

Read only. Nothing is banned or changed; a flag is a reason to look, not proof.
DATABASE_URL picks the database.
"""

from datetime import timedelta
from statistics import median
from typing import Any

from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.db.models import Account, GameSession, Question, SessionOwner, UserAnswer
from app.db.session import engine
from app.engine import clock

DAYS = 30
FAST_SECONDS = 3.0  # typical time per correct answer below this is faster than most people read
FAR_ABOVE = 3  # times the median run, once there are enough runs to have a median
MIN_RUNS = 10


def build(db: Session) -> list[dict[str, Any]]:
    seconds = extract("epoch", UserAnswer.created_at - Question.started_at)
    # an account keeps one daily session for good, so a daily run is a session and a date
    day = func.coalesce(Question.payload["daily"]["day"].astext, "")
    runs = db.execute(
        select(
            Account.username,
            GameSession.mode,
            func.sum(UserAnswer.points),
            func.count(),
            func.percentile_cont(0.5).within_group(seconds),
        )
        .join(SessionOwner, SessionOwner.account_id == Account.id)
        .join(GameSession, GameSession.id == SessionOwner.session_id)
        .join(Question, Question.session_id == GameSession.id)
        .join(UserAnswer, UserAnswer.question_id == Question.id)
        .where(
            UserAnswer.result == "correct",
            GameSession.mode.in_(("daily", "endless")),
            UserAnswer.created_at >= clock.now() - timedelta(days=DAYS),
        )
        .group_by(Account.username, GameSession.id, day)
    ).all()
    typical = {
        m: median(r[2] for r in runs if r[1] == m)
        for m in {r[1] for r in runs}
        if sum(r[1] == m for r in runs) >= MIN_RUNS
    }
    out = []
    for name, mode, score, right, secs in runs:
        why = []
        if right >= 3 and secs < FAST_SECONDS:
            why.append(f"typical answer {secs:.1f} s")
        if mode in typical and score > FAR_ABOVE * typical[mode]:
            why.append(f"score over {FAR_ABOVE}x the typical {typical[mode]:.0f}")
        if why:
            out.append({"username": name, "mode": mode, "score": score, "why": ", ".join(why)})
    return sorted(out, key=lambda r: -r["score"])


def main() -> None:
    with Session(engine) as db:
        rows = build(db)
    for r in rows:
        print(f"{r['score']:>8}  {r['mode']:<9}{r['username']:<24}{r['why']}")
    print(f"{len(rows)} run(s) to look at, from the last {DAYS} days")


if __name__ == "__main__":
    main()
