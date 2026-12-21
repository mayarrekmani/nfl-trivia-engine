"""R37: nothing sent before the reveal identifies an answer."""

import pytest
from fastapi.testclient import TestClient
from helpers import STAT_MODES, dump, generate, post, reveal, validate
from oracle import League

ALLOWED_SEARCH = {"player_id", "name", "position", "first_season", "last_season"}


def assert_no_leak(
    body: object, league: League, pids: set[str], *, spare: set[str] = frozenset()
) -> None:
    text = dump(body)
    for pid in pids - spare:
        name = league.players[pid]["display_name"]
        assert pid not in text, f"id {pid} leaked"
        rest = (
            text  # "A Smith Jr." may be shown; that is not a mention of the other player "A Smith"
        )
        for other in (p["display_name"] for p in league.players.values()):
            if other != name and name in other:
                rest = rest.replace(other, "")
        assert name not in rest, f"name {name} leaked"


@pytest.mark.parametrize("mode", STAT_MODES)
@pytest.mark.parametrize("difficulty", ["easy", "expert"])
def test_R37_stat_modes_leak_no_eligible_player_before_reveal(
    client: TestClient, league: League, mode: str, difficulty: str
) -> None:
    for _ in range(4):
        sid = post(
            client, "/game/session", mode=mode, difficulty=difficulty, round_type="unlimited"
        )
        bodies = [sid]
        ch = post(client, "/game/next", session_id=sid["session_id"])
        bodies.append(ch)
        ref = (ch.get("reference_player") or {}).get("name")
        eligible = set(league.eligible(ch))
        spare = {p for p in eligible if league.players[p]["display_name"] == ref}
        assert ch["eligible_count"] == len(eligible)  # a count is allowed, members are not
        bodies.append(client.get(f"/game/session/{sid['session_id']}").json())
        bodies.append(validate(client, ch["challenge_id"], answer="Zzyzx Notaplayer"))
        wrong = next(p for p in league.values(ch) if p not in eligible)
        bodies.append(validate(client, ch["challenge_id"], player_id=wrong))
        for b in bodies:
            assert_no_leak(b, league, eligible - {wrong}, spare=spare)
        # the next round may name a player of the finished one, so check it against its own answers
        after = post(client, "/game/next", session_id=sid["session_id"])
        ref = (after.get("reference_player") or {}).get("name")
        own = {p for p in league.eligible(after) if league.players[p]["display_name"] != ref}
        assert_no_leak(after, league, own)
        # but the round just ended by next() may now be shown
        assert reveal(client, ch["challenge_id"])["eligible_count"] == len(eligible)


def test_R37_identification_leaks_no_target_and_only_the_named_guess(
    client: TestClient, league: League
) -> None:
    for _ in range(6):
        ch = generate(client, mode="player_identification", difficulty="random")
        target = league.target(ch)["player_id"]
        guess = next(q for q in league.players if q != target)
        bodies = [
            ch,
            client.get(f"/game/session/{ch['session_id']}").json(),
            validate(client, ch["challenge_id"], answer="Qwx Nobody"),
            validate(client, ch["challenge_id"], player_id=guess),
        ]
        shown = set(ch.get("choices") or [])  # easy lists four names by design: no ids, no more
        assert not shown or len(shown) == 4
        spare = {p for p, v in league.players.items() if v["display_name"] in shown}
        for b in bodies:
            assert_no_leak(b, league, {target}, spare=spare)
            assert target not in dump(b)  # the id never leaves, even when the name is an option
        assert guess in dump(bodies[-1])  # the user's own guess is echoed, nothing else
        keys = set(ch) - {
            "challenge_id", "session_id", "mode", "prompt", "rules_text", "difficulty",
            "round_type", "created_at", "starts_at", "ends_at", "server_now", "attempts_left",
            "headshot_url", "choices",
        }  # fmt: skip
        assert all(ch[k] is None for k in keys), {k: ch[k] for k in keys}


def test_R37_search_returns_only_the_contract_fields(client: TestClient) -> None:
    for q in ("Jay", "Oka", "br"):
        for row in client.get("/players/search", params={"q": q}).json():
            assert set(row) == ALLOWED_SEARCH


def test_R37_the_leak_check_still_sees_a_name_beside_its_longer_namesake(league: League) -> None:
    names = {p["display_name"]: pid for pid, p in league.players.items()}
    short, long = next((a, b) for a in names for b in names if b.startswith(a + " "))
    assert_no_leak({"shown": long}, league, {names[short]})
    with pytest.raises(AssertionError):
        assert_no_leak({"shown": f"{long} and {short}"}, league, {names[short]})
