"""python -m reports: questions players flagged, with counts. Read only; prints no one.

DATABASE_URL picks the database.
"""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Question, QuestionReport
from app.db.session import engine


def build(db: Session) -> list[dict[str, Any]]:
    """One row per question as asked (the same text about the same answer) and reason."""
    prompt = Question.payload["public"]["prompt"].astext
    about = func.coalesce(
        Question.payload["target_player_id"].astext, Question.payload["signature"].astext, ""
    )
    n = func.count().label("n")
    q = (
        select(n, QuestionReport.reason, Question.mode, prompt, about)
        .join(Question, Question.id == QuestionReport.question_id)
        .group_by(QuestionReport.reason, Question.mode, prompt, about)
        .order_by(n.desc(), Question.mode, prompt)
    )
    keys = ("count", "reason", "mode", "prompt", "about")
    return [dict(zip(keys, row, strict=True)) for row in db.execute(q)]


def main() -> None:
    with Session(engine) as db:
        rows = build(db)
    for r in rows:
        print(f"{r['count']:>4}  {r['reason']:<13}{r['mode']:<24}{r['prompt']}  {r['about']}")
    print(f"{sum(r['count'] for r in rows)} report(s)")


if __name__ == "__main__":
    main()
