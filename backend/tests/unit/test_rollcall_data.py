"""R1048, R1049: the committed Roll Call lists are sound and hold facts anyone can check."""

from datetime import date, timedelta

from app.engine import tuning as t
from app.nfl import rollcall
from rollcall_data.__main__ import first_team_ap, short_positions

ALL = rollcall._read(str(rollcall.FILE))
BY_ID = {p["id"]: p for p in ALL}


def names(puzzle_id: str) -> set[str]:
    return {a["name"] for a in BY_ID[puzzle_id]["answers"]}


def test_R1048_every_list_has_unique_matched_answers() -> None:
    assert len(BY_ID) == len(ALL)
    for p in ALL:
        ids = [a["player_id"] for a in p["answers"]]
        assert rollcall.MIN_ANSWERS <= len(ids) <= rollcall.MAX_ANSWERS, p["id"]
        assert len(set(ids)) == len(ids), p["id"]
        assert all(a["player_id"] and a["name"] and a["hint"] for a in p["answers"]), p["id"]
        assert p["rule"] and p["source"], p["id"]


def test_R1048_counts_match_each_family() -> None:
    for p in ALL:
        n = len(p["answers"])
        if p["family"] == "top_ten":
            assert n >= 10, p["id"]
        if p["family"] == "team_leaders":
            assert n >= 31, p["id"]
        if p["family"] == "all_pro":
            assert n >= 22, p["id"]
        if p["family"] == "super_bowl":
            assert n >= 22, p["id"]


def test_R1048_facts_anyone_can_check() -> None:
    assert "Adrian Peterson" in names("top10-rushing_yards-2012")
    assert "Peyton Manning" in names("team-passing_yards-2013")
    assert "Michael Strahan" in names("sacks10-2001")
    assert "Drew Brees" in names("decade-passing_yards-2010")
    assert "Patrick Mahomes" in names("sb-2022-KC")
    assert {"Tom Brady", "Randy Moss", "Adrian Peterson"} - names("allpro-2007") == {
        "Adrian Peterson"  # not an Associated Press first-team pick that season
    }
    assert "J.J. Watt" in names("allpro-2012")


def test_R1049_the_schedule_alternates_and_does_not_repeat_within_60_days() -> None:
    days = [t.ROLLCALL_EPOCH + timedelta(days=k) for k in range(120)]
    got = [rollcall.scheduled(d, ALL) for d in days]
    honors = [p["family"] in rollcall.HONORS for p in got]
    assert all(a != b for a, b in zip(honors, honors[1:], strict=False))
    for k in range(len(got) - 60):
        assert got[k]["id"] not in {p["id"] for p in got[k + 1 : k + 60]}
    assert rollcall.scheduled(date(2027, 1, 1), ALL) == rollcall.scheduled(date(2027, 1, 1), ALL)


def test_R1048_only_associated_press_first_teamers_are_read() -> None:
    page = """{|
|-
|[[Running back]]
| [[A One]], Here (AP, PFWA)<BR>[[B Two]], There (PFWA)
| [[C Three]], Elsewhere (AP-2)
"""
    assert [(pos, n) for pos, n, _ in first_team_ap(page)] == [("Running back", "A One")]


def test_R1048_ties_and_footnotes_do_not_hide_a_first_teamer() -> None:
    page = """{|
|-
|align=center|[[Linebacker|Inside linebacker]]{{ref label|b|b|b}}
|[[A One]], Here (AP-t, PFWA)<br/>[[B Two]], There (AP, PFWA), <br> [[C Three]] (SN)
| [[D Four]] (AP-2)
"""
    got = [(pos, n) for pos, n, _ in first_team_ap(page)]
    assert got == [("Inside linebacker", "A One"), ("Inside linebacker", "B Two")]


def test_R1048_a_team_with_a_gap_is_spotted() -> None:
    assert "quarterback" in short_positions(["Running back", "Guard"], 2009)
    for p in ALL:
        if p["family"] == "all_pro":
            assert not short_positions([a["hint"] for a in p["answers"]], p["seasons"][0]), p["id"]


def test_R1048_more_facts_anyone_can_check() -> None:
    for year, name in (
        (2009, "Peyton Manning"),
        (2014, "DeMarco Murray"),
        (2005, "Steve Hutchinson"),
    ):
        if f"allpro-{year}" in BY_ID:
            assert name in names(f"allpro-{year}")
    assert not any(p["seasons"][1] >= date.today().year for p in ALL)
