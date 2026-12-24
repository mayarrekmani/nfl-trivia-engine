# Phase 7 decisions

| ID | Decision | Why |
|---|---|---|
| L0a | No real team or college logos: crest badges are drawn in code (colors plus initials). The owner may drop in real logos later at their own risk | Logos are trademarks and the repo is public |
| L0b | Only the coin caps go; XP, training point and pack caps stay | The brief names coins; XP caps still stop farming scripts |
| L1a | Anonymous rounds are tied to the browser's `x-player` id in a new table (migration 0015); sessions from before the deploy stay open to anyone holding their id | The alternative would break rounds already open at deploy time |

| L1b | New tables are optional at runtime (checked with `has_table`): main deploys before the owner migrates | Otherwise the live site would fail on every new round until section K is done |
| L1c | The leaderboard's level filter starts at All and never changes the difficulty played; the Daily has none | The saved level hid scores made at other levels, which is why the board looked broken |
| L1d | #67: one stylesheet and a reserved header strip; a phone measurement is repeated in L11 | Bounded effort |

| L1e | A streak pack needs a round that still paid XP, so the mode's daily XP cap also bounds it | Otherwise a script could farm packs all day |

| L2a | An account that already saw the walkthrough anywhere is not shown it again; a browser that saw it does not show it to a new account made there | The same person, once is enough |
| L2b | The repository, domain and storage keys keep the old name; the how-to mentions the Daily Challenge until L10 | Renaming them would lose saved progress |
| L3a | The next round is made on the server while the result is read, but nothing about it is sent until Next: one short request remains | Sending it early would let a player read a question and drop it for free, and start timers while they read |
| L3b | Endless is not prepared ahead: its step count and lives come from the rounds made. It keeps its keyed card and skeletons | Preparing would change run accounting |
| L3c | One roulette round in four (`MILESTONE_CHANCE`) is a single-season milestone, only with one answer, regular season and the full season range; it counts for Roulette quests and boards | A chosen setup must be honoured |
| L3d | Card flipping (R630) is built in L4 with the stats it shows on the back | Cards have no back worth showing before then |
| L4a | The five stats live in the card's stored `inputs`, so there is no migration; the card shows its old stat line until the data reload | Production deploys before the owner reloads |
| L4b | Clutch is moved onto the rating's 55-99 scale before weighing 15% (rating v3) | A plain average would have lowered almost every card |
| L4c | Jerry Rice, Deion Sanders and Jaylen Waddle are added to the catalogue (538 cards, all 535 old ids kept). Trent Williams has none: the data cannot rate linemen | The brief names them as anchors |
| L4d | Strength, speed, defense proxies and postseason-based clutch: docs/game-design.md | nflverse season totals hold no 40-yard time or fourth-quarter split |
| L4e | A career card now shows the team the player played most games for (58 cards corrected) | The old choice depended on row order |
| L5a | Double spin is exact, not best-effort: the best lineup gives each spin its own slot and never uses a player twice, so no on-screen caveat | A small search solves it |
| L5b | Today's draft has no double spin | It must be the same for everyone, and its order is fixed by team |
| L5c | A filled field circle opens the player's best catalogue card (it flips); without one, the picture and name | A lineup pick is a player, not an owned card |
| L6a | Crests are a shield drawn in code: team colours from the data, college colours in `nfl/grid.py`, initials, never a logo | L0a |
| L6b | "Went to X" now reads "Played at X" on the Grid; milestone, draft and position headers stay words | R662 |
| L7a | The Squad page stays until L8 ships its replacement: removing it now would leave live Season and Battles with no squad editor | R673 |
| L7b | `/ultimate` and `/history` redirect (temporary) to Collection and to the History tab of the Hall of Fame | R673 |
| L7c | The pack opening loads each card from the existing card endpoint while the pack charges; the buy endpoint is unchanged | R671 |
| L8a | A season matchup is 70% rating, 30% the five stats by position; on-screen power stays the rating average | R682 |
| L8b | Clutch question at the season's chosen difficulty, photo, stat or clue round; one per game, +8 points | R683 |
| L8c | Sim to end stops once before the playoffs, then plays through them; it asks no questions | R682 |
| L8d | Unanswered clutch rounds of all three kinds follow a guest into a new account | R600 |
| L9a | The hand is five owned cards (squad first), not only the squad: a Starter squad cannot fill five | R690 |
| L9b | Position bonus is a flat +5 and there is no rarity bonus: one rule to read on screen (the kickoff had +2 or +3 and a rarity bonus) | R690 |
| L9c | Trophies are 3 for a win, 1 for a draw, none lost: nothing is taken away, as everywhere on this site (the kickoff had +10 and -5) | R692 |
| L9d | A practice win pays a little (5 coins, 10 XP); an online win 40 and 80, a pack every 5th | R693 |
| L9e | Online needs a signed-in account, so there is a display name to show; guests practise | R692 |
| L9f | A battle from before v1.5.0 has no hand and is dropped; stars are untouched, so no data migration | R694 |
| L10a | The run replaces the three daily rounds; the daily grid and Daily Connections stay | R700 |
| L10b | Endless stays as unranked practice (its board tab is gone); merging it away would leave nothing to practise on | R700 |
| L10c | Each step is built by the first player to reach it and stored, so the run is the same without seeding every generator | R700 |
| L10d | Run rounds are tagged `run`; old three-round dailies count on no board and win no prize (streak days still do) | R701 |
| L10e | Ties share a rank and all get the pack; a day settles up to 7 days late, and never before it has ended | R702 |
| L10f | Accepted: by replaying as a guest, someone can learn today's run before playing it ranked, and win the prize that way. Stopping it means no guest play or no shared run | R700 |

## UX review

L1: the level-up gift is a full dialog with confetti; the header shows the next gift. Looked at again in L2 with the new home page.

L2: stats card pushed every mode below the fold (moved under the tiles); the header mark was unreadable in the dark theme (now takes the text colour). The desktop header still wraps to two rows of links; L7 removes pages.

L3: the column beside the spinning wheel was blank (now a skeleton the size of the card); a second Connections card stayed on screen after Next (two siblings had one key).

L4: the card front leads with the five stats in one row and a Flip pill; the season's numbers moved to the back.

L5: the lineup list had turned into tall empty cards (album styles leaking); the highlighted slot gave away the position wheel before it stopped.

L6: the data-table padding squeezed the squares; hidden tooltips still widened the page.

L7: odds tables cut off Elite and Iconic (now one row per rarity); sticker names were painted under the fade; filtered stickers were oversized.

L8: board names broke mid-word on phones (last name only there); the card list sat below the preview; the board stretched on desktop.

L9: the round prompt sat left of the stage on desktop; the finale word widened the page while landing; a white button was unreadable on the result panel in the dark theme; "Tennyson takes the round" did not say whose.

L10: a one-guess step said how many guesses were left twice.

L11: the footer jumped when Packs loaded (CLS 0.23, now 0); the README pictures were retaken with the test league. Videos were not recorded; screens were reviewed from screenshots at both widths.
