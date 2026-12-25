# ruff: noqa: F811
"""R928: a player can flag their own question once, with a listed reason; the owner sees counts."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_progress import me

import reports
from app.config import settings
from app.db.models import QuestionReport


def deal(client, who) -> str:
    body = {"mode": "player_identification"}
    return client.post("/game/generate", json=body, headers=who).json()["challenge_id"]


def test_R928_one_report_per_question_and_the_owner_gets_counts(client, db: Session) -> None:
    who, other = me(), me()
    cid = deal(client, who)
    body = {"challenge_id": cid, "reason": "bad_photo"}
    assert client.post("/game/report", json=body, headers=other).status_code == 404
    for _ in range(2):
        assert client.post("/game/report", json=body, headers=who).status_code == 204
    assert db.scalar(select(func.count()).select_from(QuestionReport)) == 1
    [row] = reports.build(db)
    assert (row["count"], row["reason"]) == (1, "bad_photo")


def test_R928_only_listed_reasons_and_no_free_text(client) -> None:
    who = me()
    cid = deal(client, who)
    for bad in ({"reason": "rude words"}, {"reason": "other", "note": "free text"}):
        r = client.post("/game/report", json={"challenge_id": cid, **bad}, headers=who)
        assert r.status_code == 422


def test_R928_reports_are_rate_limited(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "rate_limit", True)
    body = {"challenge_id": "00000000-0000-0000-0000-000000000000", "reason": "other"}
    codes = [client.post("/game/report", json=body).status_code for _ in range(12)]
    assert 429 in codes
