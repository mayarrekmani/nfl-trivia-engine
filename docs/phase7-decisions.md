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

## UX review

L1: the level-up gift is a full dialog with confetti; the header shows the next gift. Looked at again in L2 with the new home page.

L2: stats card pushed every mode below the fold (moved under the tiles); the header mark was unreadable in the dark theme (now takes the text colour). The desktop header still wraps to two rows of links; L7 removes pages.
