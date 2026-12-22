"""R313: one team rule. A single-season question means the team of that season; a career question
means any season. The words, the answer set and the validator must agree."""

from fastapi.testclient import TestClient
from helpers import generate
from oracle import League, tid

from app.db.models import Question
from app.nfl import eligibility

ROUNDS = 500


def test_R313_text_answer_set_and_validator_agree(client: TestClient, db, league: League) -> None:
    seen = {"season": 0, "career": 0}
    for i in range(4 * ROUNDS):
        if min(seen.values()) >= ROUNDS:
            break
        mode = "random_generator" if i % 4 == 0 else "statistical_roulette"
        ch = generate(client, mode=mode)
        if not ch["team"]:
            continue
        seen[ch["scope"]] += 1
        name = ch["team"]["name"]
        words = "that season" if ch["scope"] == "season" else "at any time"
        assert f"who played for the {name} {words}" in ch["prompt"]
        assert f"Players count if they played for the {name} in" in ch["rules_text"]
        rules = db.get_one(Question, ch["challenge_id"]).payload["rules"]
        want = league.eligible(ch)
        got = {pid for pid, _ in eligibility.eligible(db, rules)}
        assert got == set(want) and len(got) == ch["eligible_count"], ch["prompt"]
        first, last = eligibility.team_seasons(rules)
        for pid in list(want)[:2]:
            assert eligibility.player_info(db, rules, pid)[1]
        outsider = next(
            (p for p in league.players
             if not league.played_for(p, tid(ch["team"]), first, last, ch["include_postseason"])),
            None,
        )  # fmt: skip
        if outsider:
            assert not eligibility.player_info(db, rules, outsider)[1]
    assert min(seen.values()) >= ROUNDS, seen
