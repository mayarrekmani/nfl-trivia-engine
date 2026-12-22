# Phase 5 decisions

## QA issues (v1.3.0, 2026-12-22)

| ID | Issue | Outcome |
|---|---|---|
| C1 | Career Detective photo blurred only in CSS | fix J1, R301 |
| H1 | Pack purchase fails with 422 (proxy drops Idempotency-Key) | fix J2, R304 |
| H2 | Squad DEF slot accepts only LB | fix J3, R310 |
| H3 | Team rule contradicts the question text | fix J4, R313 |
| H4 | Easy Detective has one clue, Next disabled | fix J4, R314 |
| H5 | Reward cards and catalogue disagree on rarity | fix J3, R307; J2b, R323 |
| H6 | Missing stars and odd ratings | fix J3, R308, R309 |
| M1 | Hall of Fame lineups 500 | fix J3, R312 |
| M2 | Endless sends hidden Easy choices | fix J1, R302 |
| M3 | Dream Team give-up pays out | fix J1, R303 |
| M4 | Easy players obscure; copy does not fit four choices | copy fixed J4, R315; fame pool deferred: needs a fame data rework, not in the brief |
| M5 | Phone hides choices; Daily box below the fold | fix J5, R320 |
| M6 | History shows raw ids | fix J4, R316 |
| M7 | Pre-1999 career totals, cutoff mismatch, escaped ampersand | deferred: data starts in 1999; ampersand and labels checked in J6 |
| M8 | Difficulty handling | fix J4, R315; Medium/Hard tier order deferred with M4 |
| M9 | Jersey 100 cut to 10 | deferred: not in the brief |
| M10 | Daily caps not shown | fix J2, R306 |
| L1 | Empty quest bars look full | deferred: not in the brief |
| L2 | Daily count missing on home | fix J4, R316 |
| L3 | Unexplained disabled Upgrade; developer text | fix J2, R305 and J4, R314 |
| L4 | Jr. listed above exact match | fix J4, R317 |
| L5 | No credit on nfl.com headshots; slow images | credit fixed J6, R321; speed deferred |
| L6 | Squad overall not live; plain image; one player in two slots | live overall fix J3, R311; image and duplicate player deferred |
| L7 | Duplicate requests on load | deferred: harmless |
| L8 | Modern franchise names on old careers | fix J6, R321 |
| L9 | Lowercased team name; mixed position filter | fix J4, R316 and J3, R310 |
| L10 | CSRF token in localStorage; share link outlives account | wont-fix: the token is useless without the httpOnly cookie, and the share page shows no user data |
| L11 | 19 nav links; trophy case buried | deferred: not in the brief |
| L12 | Obscure Grid examples | deferred: not in the brief |
| L13 | No boards for Dream Team, Connections, Milestones | deferred: new feature |

## Choices

| ID | Decision | Why |
|---|---|---|
| C1 | Requirement R300+n is item n of the brief | Traceable both ways |
| J1a | A round is completed when it was answered, ran out of guesses or time, or all picks are made. Anything else is a give-up: no correct credit, streak, quests, achievements or cards | It is read from stored data, so leaving a round counts like giving up |
| J1b | A given-up Dream Team or Grid pays 10 XP per validly scored pick, at most 60 (`XP_GIVE_UP_PICK`, `GIVE_UP_XP_CAP`); other modes pay nothing | The brief asks for scaled-down, capped pay |
| J1c | The daily streak, for accounts and in the browser, needs completed rounds | Giving up never pays a streak |
| J1d | The Detective photo is the last clue on Easy too | Sorted first, it was the whole puzzle and disabled "Next clue" |
| J2b-a | Rounds claimed from now on carry a `no_card` mark; the old card book lists only rounds without it | Grandfathers every earned card with no migration and no cut-off date |
| J2b-b | Free packs (Starter, card-count goals) are opened on the Packs page; a purchase may not use their keys | One function writes ownership |
| J2b-c | Times used and the waiting goal packs live in the progress state | No migration |
| J2b-d | On sign-up import, a goal both records were paid for is counted once | The old move would have collided on its unique key |
| J3a | Ratings v2 (formula and floors in docs/game-design.md). Migration of ratings: card ids stable, rating, rarity and series updated in place by the loader; ownership rows untouched. A Legend card under 90 becomes "Peak Season" | R309; no schema change |
| J3b | A player who shares a name uses the performance percentile as attention; a photo-less player above the Easy cut is Medium | These two rules had left stars with no card or a low tier |
| J3c | A career that began before 1999 is not marked down for volume below its career percentile | The data starts in 1999 |
| J3d | Wont-fix: 18 Easy-tier kickers, punters and linemen have no card (listed in backend/tests/test_ratings.py) | The data holds no stats to rate them from |
| J3e | In the squad, FB counts as RB | One normalizing function for every position (`app/nfl/positions.py`) |
| J4a | Team rule: a single-season question means the team of that season (the total still includes games for other teams that year); a career question means any season in the range. One function, `eligibility.team_seasons` | R313 |
| J4b | Surprise rounds: the rate is `SURPRISE_CHANCE` of all rounds, never two in a row, also in Career Detective and Milestones (double points there) | R318. Cause of "never seen": at most one per stored session, and only three modes could have one |
| J4c | Difficulty is one setting: choosing it on any screen saves it, and it can be changed at round end (not inside an Endless run). Expert and Random stay per session | R315 |
| J4d | Team-rule, clue-count and answer-set reports from QA: the 82 quarterbacks for a 3,500-yard season are all of them (83 in the current data), not an Easy limit | R319, confirmed not a bug |

## Easy answer-set sizes (R319)

Valid answers per round on real data, 60 rounds each (Easy limits which question is asked, never who is accepted):

| Mode | Easy min / median / max | Medium min / median / max |
|---|---|---|
| Statistical Roulette | 15 / 112 / 304 | 8 / 64 / 170 |
| Milestones | 68 / 199 / 316 | 42 / 110 / 199 |
| NFL Roulette (removed in J5c) | 5 / 6 / 6, and 50 of 60 spins found no round | 3 / 3 / 6 |

Who's That Player and Career Detective have one answer. Grid squares fit at least 3 Easy-tier players; Dream Team slots at least 3.
| J5b-a | The wheel waits for a "Spin the wheel" press on each new pick (Space or Enter); a re-spin turns by itself. The answer box appears when the wheel stops | R327 |
| J5b-b | Surprise rounds show a small wheel of the two bonuses inside the question card, without blocking the answer | R326 |
| J5b-c | Statistical Roulette keeps its own team or category wheel | It already is a drawn wheel |

## J5c removals
| Id | Decision | Why |
|---|---|---|
| J5c-a | NFL Roulette (`random_generator`, `/wheels`) is retired: `NFL_ROULETTE = False` stops new rounds, the old address redirects home, its history and leaderboard stay (labelled "retired"). The page is in git history if it is wanted back | R329, owner |
| J5c-b | "Wheel deal" became "Link up" (25 Connections wins, old NFL Roulette wins still count); the daily quest became "Win Connections rounds" under the same id | No progress goes backwards |
| J5c-c | The progressive photo option, its endpoint and Pillow are removed | R328, owner |

Modes that remain (ask if any other should go): Who's That Player, Statistical Roulette, Career Detective, Dream Team (classic and spin), Grid, Endless, Connections, Milestones, Daily Challenge.

## Known after the J7 local QA pass
- `/cards` (the book of cards earned before packs) reads "Cards: 0" for anyone who joined later. Left in place; the owner can ask for it to be removed.

## J6b sticker album
| Id | Decision | Why |
|---|---|---|
| J6b-a | A page is one position group and series, 12 slots ordered by name: 3 across on phones, 4 on desktop | Pages must be the same for every screen, because a finished page pays |
| J6b-b | A finished page pays 5 coins a slot, once, through the wallet ledger (reason `page`); no card, no migration | Small pages must not be worth as much as full ones |
| J6b-c | A missing slot's rating and rarity are not sent with it; the rarity and rating filters match owned cards only | R330 |
| J6b-d | The NEW badge is remembered in the browser and goes when the card is viewed | No migration; on a first visit every owned card is new |
