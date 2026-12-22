# Data rules

## Participation rule
A player played for a team in a season and season type when at least one weekly stat row exists for that player, team, season and season type. Rows with zero stats count. Contracts, practice squads and rosters without a weekly row do not.

Team rule in questions ("who played for X"): a single-season question counts only that season's team (the player's total still includes other teams that year); a career question counts any season in the range.

## Season types
`REG` and `POST` (wild card to Super Bowl) are separate rows in every table and are never summed unless a challenge's rules ask for it. `games.game_type` keeps the schedule's REG, WC, DIV, CON or SB; `season_type` is derived from it (REG to `REG`, the rest to `POST`).

## Season and career rows
- `player_season_stats`: weekly rows summed per player, season, season type and team. `games` is the number of games with a recorded stat, which can be lower than games played (Jason Witten: 261 of 271). `def_sacks` is `numeric(6,1)` so half sacks stay exact; every other stat is an integer.
- `player_team_history`: the same keys, so a traded player (Randy Moss 2010: NE, MIN, TEN) has every team.
- `player_career_stats`: cumulative sums per player and season type, one row per season played (`season_through`). A cutoff of year Y reads the row with the largest `season_through` not above Y. Seasons the player missed have no row.
- Every import checks that every career row equals the running sum of the season rows; a mismatch aborts the import.

## Cutoffs
Nothing after the cutoff season is counted. The default cutoff is the latest complete season; the season in progress is partial.

## Team mapping
Stats already use LA, LAC and LV in every year. Schedules and `load_teams` also carry OAK, SD, STL and LAR. All are mapped to LV, LAC and LA (OAK to LV, SD to LAC, STL and LAR to LA), and the `teams` table holds the 32 canonical codes. Franchise relocations are one team in the data.

## Position groups
`players.position_group` is the nflverse value: QB, RB (includes FB), WR, TE, DL (DE, DT, NT), LB (ILB, MLB, OLB) and DB (CB, S, FS, SAF) map one to one to the groups in `docs/api.md`. OL and SPEC (K, P, LS) also occur and are not offered by any category. Nine players have none.

## Aliases
Built from `display_name` and from the first, common first and football names plus the last name, each with and without the suffix, plus everyday short forms (Matthew: Matt). Nicknames the source does not hold, such as Hollywood Brown, are not accepted. All are normalised by `app.nfl.names.normalize` (case, accents, punctuation, spacing, initials), the same function used for submitted answers. One normalised alias may belong to several players (for example "aaron brown" has 5); the game must treat that as ambiguous. Duplicate `gsis_id` values abort the import.

## Players
`first_season`, `last_season` come from the ingested weekly rows, not from the source's rookie year. `active` is false when the source status is RET or the player has no stat row in the two newest seasons, so injured, suspended and unsigned players are not shown as retired. Stat rows for players missing from `load_players` (61) and rows without a team (1: Steve Bono, 1999 week 9, -2 rushing yards) are dropped, counted and printed; more than 1% of rows aborts the import, and so does any duplicate weekly row.

## Headshots
The NFL image host answers 200 with one generic helmet picture for players it has no photo of, which covers nearly everyone whose last season was 2016 or earlier. The import therefore sends a HEAD request for each player with statistics (no image is downloaded or stored) and clears `headshot_url` when the link is broken or when more than 10 links share one picture. Links ask the host for a 480px version. Results are cached per link in `data/raw/headshots.json`; delete that file to check every link again. "Who's that player?" serves only players with a verified photo. The import stops if more than 5% of the checks get no answer.

## Refresh
One transaction: teams, players and games are upserted (never deleted, since sessions and answers point at them); aliases and all stat tables are replaced by the new data. Any failed check rolls everything back.

## Known discrepancies
- DeMarcus Ware sums to 139.0 regular-season sacks (2005-2016) against 138.5 in published records. Weekly rows, season-level rows and play-by-play sack credits (full plus half credits) all give 139.0 in every season, so the difference is not in the ingestion. It is a source difference; no number is patched by hand. Reference-record tests should allow for it or use another player.
- Julius Peppers sums to 159.0 regular-season sacks (2002-2018) against 159.5 in published records, the same pattern: weekly rows, season-level rows and play-by-play credits agree in every season. Sack totals can therefore differ by half a sack from published records; use them with that tolerance, and never patch a number by hand.
- Yardage differs slightly from recalled published totals in the weekly rows (regular season): Brady passing 89,216 vs 89,214, Brees passing 80,369 vs 80,358, Fitzgerald receiving 17,493 vs 17,492, Tomlinson rushing 13,686 vs 13,684. Career rows equal the weekly sums, so the difference is in the source; touchdown, reception and interception records match exactly. Yardage thresholds should allow a small tolerance.
- 1999-2001 `def_sacks` totals are 1238, 1214 and 1190 against 1241, 1217 and 1196 sack plays in play-by-play; the gap is plays without an individual credit, so coverage is complete.

## Defensive and fantasy columns (Phase 2)
- `def_tackles` = `def_tackles_solo` + `def_tackles_with_assist` + `def_tackle_assists` (combined tackles). Luke Kuechly sums to 1,092 and 7 forced fumbles, matching published records. Forced fumbles can differ from published totals by one or two for some players.
- `fantasy_points_ppr` is nflverse's own PPR scoring, summed with two decimals.
- Tackle categories cover DL, LB and DB only.

## Career Detective (Phase 2)
- Draft, college, height, weight, jersey number and rookie season come from the nflverse players dataset (`player_bio`). No draft year means undrafted. The jersey number is the one the source lists, usually the latest.
- Eligible: rookie season 1999 or later (the whole career is in the data), every clue value present, a verified headshot.
- Difficulty is the player's best career category total as a percentile among the eligible players of the position group: easy 90-100, medium 75-90, hard 50-75, expert 25-50. Lower bounds are included, upper bounds are not.
- There are no awards data yet, so clue 5 is height, weight and number.

## Dream Team (Phase 2)
- Value: career regular-season total through the cutoff. Offense: `fantasy_points_ppr`. Defense (DL, LB, DB): combined tackle 1, sack 4, interception 5, forced fumble 3. A constraint limits who can be picked, not which seasons count.
- Eligible: position QB, RB, WR, TE, DL, LB or DB and a value above zero. Team and decade use team participation (any season type) through the cutoff; college matches any listed college.
- Decades are 2000s (1999-2009), 2010s and 2020s; 1999 is the only season of the nineties in the data.
- A pick's share is its value over the best value in the eligible pool for that slot. The total is the lineup sum over the optimal lineup: best QB, TE, two RB, two WR and defender, then FLEX from the rest.
- A constraint is offered only if it leaves at least 3 QB, 3 TE, 5 RB, 5 WR, 5 defenders and 12 FLEX candidates. College draws from the 40 colleges with most players.
- Name themes match whole words of the name, ignoring case, accents and suffixes. Lists are in `backend/app/nfl/themes.json`.

## Grid (Phase 2)
- Criteria, all through the cutoff: team participation (any season type), a regular-season career milestone (passing 20,000 yards or 100 TDs, rushing 5,000 yards or 30 TDs, 400 receptions, receiving 6,000 yards or 40 TDs, 50 sacks, 20 interceptions, 500 tackles, 15 forced fumbles), drafted in round 1, undrafted (no draft year), one of 12 fixed colleges, position group.
- Every square has at least 3 eligible players. A correct square scores `100 * sqrt(3 / eligible)`, at least 10: it is based on how many players fit, not on what other people answered.
- A player can be used once. Unknown names, filled squares and repeated players cost no guess.

## Connections
Players with a headshot whose rookie season is 1999 or later, so their whole career is loaded. Links: team played
for, college, draft class, round 1 or undrafted, position, and the grid's career milestones (regular season).
Exactly one offered link holds for all four; the grid's membership rules decide, so a missing college in the source
reads as not attended.

## Prize wheel (R326, R327)

`app/nfl/wheel.py` is the only list of what the wheel can land on. Packs: teams, colleges, letters (last or first name starts with), decades (decades, five-year spans, draft decade), names (themes and name shapes) and mixed, which adds draft round, jersey-number range and position. Every rule reads stored data: team participation and seasons from `player_team_history`, college, draft and jersey number from `player_bio` (the jersey number is the latest one, not the number at the time). The server picks the outcome first, only among values under which an open slot has an unused eligible player. A wheel has 8 to 12 wedges; with fewer playable values some repeat.

Easy draws from the 20 best-represented colleges, letters that at least 4% of players have, and prefers constraints with several well-known players; medium draws from 40 colleges, hard from 80.

Short wedge labels: team code; letters, decades and themes as they are; `Round 3`, `Undrafted`, `#80-99`, `2005-09`, `Defense`. Colleges use the table `SHORT_COLLEGES` (USC, LSU, BYU, TCU, SMU, UCF, UCLA, Miss St, N Carolina, NC State, S Carolina, Penn St, Va Tech, W Virginia); any other name has "State" shortened to "St", "University of" dropped, and is cut at 11 characters.
