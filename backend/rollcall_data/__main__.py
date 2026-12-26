"""python -m rollcall_data: write the Roll Call puzzles (facts only: ids, names, hints).

Statistical lists come from the nflverse weekly data already in data/raw, Super Bowl "starters by
snaps" from nflverse snap counts, and AP first-team All-Pro from Wikipedia (CC BY-SA, credited on
the reveal). Run `python -m ingest` first. Names that cannot be matched to one player id are listed
in unmatched.txt, and a list with more than 5% unmatched is dropped.
"""

import json
import re
from collections.abc import Iterable
from datetime import date, timedelta
from pathlib import Path

import httpx
import nflreadpy  # type: ignore[import-untyped]
import pandas as pd

from app.engine import tuning as t
from app.nfl import rollcall
from app.nfl.names import normalize, strip_suffix
from fame.wiki import AGENT, _get
from ingest.download import RAW
from ingest.transform import alias_names

HERE = Path(__file__).parent
REVIEW = HERE.parents[1] / "docs" / "rollcall-puzzles.md"
MAX_UNMATCHED = 0.05
NFLVERSE = "nflverse data"
WIKI = "Wikipedia, AP first-team All-Pro (CC BY-SA 4.0)"
API = "https://en.wikipedia.org/w/api.php?action=parse&prop=wikitext&format=json&redirects=1&page="

# column -> what the titles and rules call it
STATS = {
    "passing_yards": "passing yards",
    "rushing_yards": "rushing yards",
    "receiving_yards": "receiving yards",
    "passing_tds": "passing touchdowns",
    "receptions": "receptions",
    "def_sacks": "sacks",
    "def_interceptions": "interceptions",
}
BY_TEAM = ("passing_yards", "rushing_yards", "receiving_yards")
MIN_ALL_PRO = 22  # a full first team; a page that parses to fewer was not read properly
# All-Pro table heading -> nflverse position group, to tell namesakes apart
GROUPS = {
    "quarterback": "QB", "running back": "RB", "fullback": "RB", "wide receiver": "WR",
    "tight end": "TE", "tackle": "OL", "guard": "OL", "center": "OL", "defensive end": "DL",
    "defensive tackle": "DL", "interior": "DL", "edge": "DL", "linebacker": "LB",
    "cornerback": "DB", "safety": "DB",
}  # fmt: skip


# the page keeps the name a player had then; nflverse has the current one
RENAMED = {"Deonte Harris": "Deonte Harty"}


class Source:
    def __init__(self) -> None:
        players = pd.read_parquet(RAW / "players.parquet")
        self.names = dict(zip(players.gsis_id, players.display_name, strict=True))
        self.group = dict(zip(players.gsis_id, players.position_group, strict=True))
        self.pfr = {
            p: g for g, p in zip(players.gsis_id, players.pfr_id, strict=True) if isinstance(p, str)
        }
        self.spans: dict[str, tuple[float, float]] = {
            p: (first, last)
            for p, first, last in zip(
                players.gsis_id, players.rookie_season, players.last_season, strict=True
            )
        }
        self.aliases: dict[str, set[str]] = {}
        for p in players.to_dict("records"):
            for name in alias_names(p):
                self.aliases.setdefault(normalize(name), set()).add(p["gsis_id"])
        s = pd.read_parquet(RAW / "stats.parquet")
        # a season is listed once its playoffs have begun: until then its totals still move
        s = s[s.season.isin(s[s.season_type == "POST"].season.unique())]
        s = s[(s.season_type == "REG") & s.player_id.isin(self.names) & s.team.notna()]
        self.stats = s.groupby(["season", "team", "player_id"], as_index=False)[list(STATS)].sum()
        self.teams = dict(
            pd.read_parquet(RAW / "teams.parquet")[["team_abbr", "team_name"]].values.tolist()
        )
        self.unmatched: list[str] = []

    def match(self, name: str, season: int, position: str = "", context: str = "") -> str | None:
        """The one player of that name in the league that season. Namesakes are told apart by the
        team written beside the name, then by position; if neither settles it, nobody."""
        key = normalize(name)
        found = [
            p
            for p in self.aliases.get(key, self.aliases.get(strip_suffix(key), ()))
            if not (self.spans[p][0] > season or self.spans[p][1] < season)
        ]
        if len(found) > 1:
            mine = self.stats[(self.stats.season == season) & self.stats.player_id.isin(found)]
            on = {r.player_id for r in mine.itertuples() if self.teams.get(r.team, "?") in context}
            found = [str(x) for x in on] or found
        if len(found) > 1:
            group = next((g for k, g in GROUPS.items() if k in position.lower()), None)
            found = [p for p in found if self.group[p] == group]
        return found[0] if len(found) == 1 else None

    def answer(self, pid: str, hint: str) -> dict[str, str]:
        return {"player_id": pid, "name": self.names[pid], "hint": hint}


def puzzle(
    pid: str,
    family: str,
    title: str,
    hint: str,
    rule: str,
    seasons: Iterable[int],
    answers: list[dict[str, str]],
    source: str = NFLVERSE,
) -> dict[str, object] | None:
    if not rollcall.MIN_ANSWERS <= len(answers) <= rollcall.MAX_ANSWERS:
        return None
    years = sorted(seasons)
    old = years[-1] < 2010
    return {
        "id": pid, "family": family, "title": title, "hint": hint, "rule": rule, "source": source,
        "seasons": [years[0], years[-1]], "difficulty": "Hard" if old else "Medium",
        "answers": answers,
    }  # fmt: skip


def stat_puzzles(src: Source) -> list[dict[str, object]]:
    out = []
    seasons = sorted(src.stats.season.unique())
    totals = src.stats.groupby(["season", "player_id"], as_index=False)[list(STATS)].sum()
    for year in seasons:
        mine = src.stats[src.stats.season == year]
        for col in BY_TEAM:
            label = STATS[col]
            top = mine[mine[col] == mine.groupby("team")[col].transform("max")]
            top = top[top[col] > 0].sort_values(["team", "player_id"])
            answers = [src.answer(r.player_id, r.team) for r in top.itertuples()]
            if len({a["player_id"] for a in answers}) != len(answers):
                continue  # one player led two teams: not a clean list
            out.append(puzzle(
                f"team-{col}-{year}", "team_leaders", f"Each team's {label} leader, {year}",
                "Team",
                f"The player with the most regular-season {label} for each team in {year}. "
                "Ties are all listed.", [int(year)], answers,
            ))  # fmt: skip
        year_totals = totals[totals.season == year]
        for col, label in STATS.items():
            ranked = year_totals[year_totals[col] > 0].sort_values(
                [col, "player_id"], ascending=[False, True]
            )
            if len(ranked) < 10:
                continue
            top = ranked[ranked[col] >= ranked[col].iloc[9]]  # ties with the tenth are in
            places = top[col].rank(method="min", ascending=False).astype(int)
            out.append(puzzle(
                f"top10-{col}-{year}", "top_ten", f"Top 10 in {label}, {year}", "Place",
                f"The ten players with the most regular-season {label} in {year}. "
                "Ties with tenth place are included.", [int(year)],
                [src.answer(p, f"#{n}") for p, n in zip(top.player_id, places, strict=True)],
            ))  # fmt: skip
        sacks = year_totals[year_totals.def_sacks >= 10].sort_values("player_id")
        out.append(puzzle(
            f"sacks10-{year}", "threshold", f"10 or more sacks in {year}", "Sacker",
            f"Every player with at least 10 regular-season sacks in {year}.", [int(year)],
            [src.answer(p, "10+") for p in sacks.player_id],
        ))  # fmt: skip
    for start in (2000, 2010):
        years = [y for y in seasons if start <= y < start + 10]
        for col, label in STATS.items():
            led: dict[str, list[str]] = {}
            for year in years:
                t_year = totals[totals.season == year]
                for p in sorted(t_year[t_year[col] == t_year[col].max()].player_id):
                    led.setdefault(p, []).append(str(year))
            out.append(puzzle(
                f"decade-{col}-{start}", "decade_leaders", f"{start}s {label} leaders by year",
                "Led in",
                f"The regular-season {label} leader of each season from {start} to {start + 9}. "
                "A player who led more than once is one answer.", [int(y) for y in years],
                [src.answer(p, ", ".join(ys)) for p, ys in led.items()],
            ))  # fmt: skip
    return [p for p in out if p]


def checked(
    src: Source, p: dict[str, object] | None, listed: int, missed: list[str], share: float
) -> dict[str, object] | None:
    src.unmatched += [f"{p['id']}: {name}" for name in missed] if p else []
    return p if p and len(missed) <= share * listed else None


def super_bowls(src: Source) -> list[dict[str, object]]:
    snaps = nflreadpy.load_snap_counts(True).to_pandas()
    out = []
    for (year, team), g in snaps[(snaps.game_type == "SB") & (snaps.season >= 2012)].groupby(
        ["season", "team"]
    ):
        picked: dict[str, tuple[str, str]] = {}  # pfr id -> (position, name)
        for side in ("offense_snaps", "defense_snaps"):
            on = g[g[side] > 0].sort_values(side, ascending=False)
            if len(on) >= 11:
                for r in on[on[side] >= on[side].iloc[10]].itertuples():
                    picked[r.pfr_player_id] = (r.position, r.player)
        answers = [src.answer(src.pfr[i], pos) for i, (pos, _) in picked.items() if i in src.pfr]
        missed = [name for i, (_, name) in picked.items() if i not in src.pfr]
        name = src.teams.get(team, team)
        p = puzzle(
            f"sb-{year}-{team}", "super_bowl", f"{name}: Super Bowl starters, {year} season",
            "Position",
            f"The 11 offensive and 11 defensive players with the most snaps for the {name} in the "
            f"Super Bowl of the {year} season (starters by snaps; ties included).", [int(year)],
            sorted(answers, key=lambda a: (a["hint"], a["player_id"])),
        )  # fmt: skip
        out.append(checked(src, p, len(picked), missed, MAX_UNMATCHED))
    return [p for p in out if p]


def first_team_ap(wikitext: str) -> list[tuple[str, str, str]]:
    """(position, name, text beside it) of the AP first team, from the page's team tables."""
    found: dict[str, tuple[str, str]] = {}
    position = ""
    text = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", wikitext, flags=re.S)
    text = re.sub(r"\{\{(?:[^{}]|\{\{[^{}]*\}\})*\}\}", "", text)  # footnote templates
    for row in re.split(r"\n\|-", text):
        # the row's first cell is the position when, links unwrapped, it is only a few words
        first = re.match(r"\s*\|\s*(?:align=\"?center\"?\s*\|\s*)?([^\n]*)\n", row)
        if first:
            heading = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", first.group(1)).strip()
            if re.fullmatch(r"[A-Z][A-Za-z /-]*", heading):
                position = heading
        cell = False
        for line in row.split("\n"):
            cell = cell or line.lstrip().startswith("|")  # prose outside the tables is not a pick
            if not cell:
                continue
            for part in re.split(r"(?i:<br\s*/?>)|;|\|\|", line):
                tags = re.findall(r"\(([^()]*\bAP\b[^()]*)\)", part)
                # AP and AP-t (a tie) are first team; AP-2 is not
                if not any({"AP", "AP-t"} & {x.strip() for x in g.split(",")} for g in tags):
                    continue
                link = re.search(
                    r"\[\[(?![^\]]*season)(?:[^|\]]*\|)?([^\]]+)\]\]|'''([^']+)'''", part
                )
                plain = part.lstrip("| ").split(",")[0].split("(")[0]
                name = ((link.group(1) or link.group(2)) if link else plain).strip("' ")
                if name:
                    found.setdefault(name, (position, part))
    return [(pos, name, part) for name, (pos, part) in found.items()]


# (words in a position heading, fewest first-teamers a complete page has there)
NEEDED = {
    "quarterback": (("quarterback",), 1),
    "running back": (("running back", "halfback", "fullback", "flex"), 1),
    "receiver": (("receiver",), 2),
    "tight end": (("tight end",), 1),
    "tackle": (("left tackle", "right tackle", "tackle"), 2),
    "guard": (("guard",), 2),
    "center": (("center",), 1),
    "edge": (("defensive end", "edge"), 2),
    "interior": (("defensive tackle", "interior"), 2),
    "linebacker": (("linebacker",), 2),
    "cornerback": (("cornerback",), 2),
    "safety": (("safety", "safeties"), 2),
    "kicker": (("kicker",), 1),
    "punter": (("punter",), 1),
}


def short_positions(positions: list[str], year: int) -> list[str]:
    """The positions a parsed team has too few of, so a list with a gap is never shipped."""
    got = dict.fromkeys(NEEDED, 0)
    for position in positions:
        p = position.lower()
        if "defensive tackle" in p or "interior" in p:
            got["interior"] += 1
            continue
        for key, (words, _) in NEEDED.items():
            if any(w in p for w in words) and not (key == "kicker" and "return" in p):
                got[key] += 1
                break
    # until 2015 the AP named two inside and two outside linebackers
    need = {k: n for k, (_, n) in NEEDED.items()} | {"linebacker": 4 if year < 2016 else 2}
    return [k for k, n in need.items() if got[k] < n]


def all_pro(src: Source) -> list[dict[str, object]]:
    out = []
    last = int(src.stats.season.max())
    with httpx.Client(timeout=30, headers={"User-Agent": AGENT}) as c:
        for year in range(1999, last + 1):
            page = _get(c, f"{API}{year}_All-Pro_Team").json()
            if "parse" not in page:
                continue
            listed = first_team_ap(page["parse"]["wikitext"]["*"])
            answers: list[dict[str, str]] = []
            missed: list[str] = []
            for position, name, part in listed:
                name = RENAMED.get(name, name).replace(", Jr.", " Jr.")
                pid = src.match(name, year, position, part)
                if pid and any(a["player_id"] == pid for a in answers):
                    continue  # honored at two positions
                if pid:
                    answers.append(src.answer(pid, position.split("/")[0].strip().capitalize()))
                else:
                    missed.append(name)
            p = puzzle(
                f"allpro-{year}", "all_pro", f"{year} All-Pro team", "Position",
                f"The Associated Press first-team All-Pro selections for the {year} season.",
                [year], answers, WIKI,
            )  # fmt: skip
            # an honor list with a name missing would be wrong
            gaps = short_positions([pos for pos, _, _ in listed], year)
            if gaps:
                print(f"allpro-{year} dropped, too few: {gaps}")
            full = len(listed) >= MIN_ALL_PRO and not gaps
            out.append(checked(src, p, len(listed), missed, 0) if full else None)
    return [p for p in out if p]


def review(puzzles: list[dict[str, object]], start: date) -> str:
    rows = []
    for k in range(30):
        day = start + timedelta(days=k)
        p = rollcall.scheduled(day, puzzles)
        cells = (day, f"`{p['id']}`", p["title"], len(p["answers"]), p["difficulty"])
        rows.append("| " + " | ".join(str(c) for c in cells) + " |")
    return (
        "# Roll Call: the next 30 days\n\n"
        "Written by `python -m rollcall_data`. To veto a list, add its id to\n"
        "`ROLLCALL_BLOCKLIST` in `backend/app/engine/tuning.py`.\n\n"
        "Difficulty: a list whose last season is before 2010 is Hard, the rest Medium.\n\n"
        "| Day | Id | Title | Answers | Difficulty |\n|---|---|---|---|---|\n"
        + "\n".join(rows)
        + "\n"
    )


def main() -> None:
    src = Source()
    puzzles = stat_puzzles(src) + super_bowls(src) + all_pro(src)
    puzzles.sort(key=lambda p: str(p["id"]))
    rollcall.FILE.write_text(
        json.dumps(puzzles, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    (HERE / "unmatched.txt").write_text("\n".join(src.unmatched) + "\n", encoding="utf-8")
    REVIEW.write_text(review(puzzles, max(t.ROLLCALL_EPOCH, date.today())), encoding="utf-8")
    families: dict[str, int] = {}
    for p in puzzles:
        families[str(p["family"])] = families.get(str(p["family"]), 0) + 1
    print(f"{len(puzzles)} puzzles {families}; {len(src.unmatched)} unmatched names")


if __name__ == "__main__":
    main()
