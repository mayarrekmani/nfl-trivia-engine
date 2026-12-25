"""R821: what the round summary shows is what the ledgers hold."""

from sqlalchemy import func, select
from test_leaderboard import later, player  # noqa: F401
from test_progress import answered, claim, me

from app.db.models import UserAnswer, WalletEntry, XpAward


def test_R821_the_summary_numbers_are_the_ledger_numbers(client, db, later) -> None:  # noqa: F811
    who = me()
    cid = answered(client, db, later)
    got = claim(client, cid, who)
    assert got["xp"] == db.get_one(XpAward, cid).xp > 0
    assert got["points"] == db.scalar(
        select(func.sum(UserAnswer.points)).where(UserAnswer.question_id == cid)
    )
    assert got["coins"] == db.scalar(
        select(func.coalesce(func.sum(WalletEntry.amount), 0)).where(WalletEntry.ref == cid)
    )
    assert got["day_up"] is True
    again = claim(client, cid, who)
    assert (again["xp"], again["coins"], again["points"], again["day_up"]) == (0, 0, 0, False)
    assert claim(client, answered(client, db, later), who)["day_up"] is False
