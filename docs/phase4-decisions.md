# Phase 4 decisions

| # | Decision | Instead of | Why |
|---|---|---|---|
| B1 | Only `custom` ratings ship; Madden-sourced cards are schema ready, blocked pending permission | Importing a ratings database | No permission to reuse one |
| B2 | Fame is stored in a new `player_fame` table | A column on `players` | The API loads whole player rows and main auto-deploys, so a new column would break the live site until the owner migrates |
| B3 | Safeties and corners are one DB group | CB and S separately | The source data has one group |
| B4 | No K, P or OL cards | Cards without stats | No stats to rate them from |
| B5 | Favorite team bug cause: nothing could set it, it was derived from the players you named. It is now chosen, stored as a team ID in the avatar | Keeping the guess | It is the reported bug |
| B6 | Jersey number bug causes: the number box turned empty into 0 (typing gave "08"), had no 00, and sat below a 40-item trophy case. Now a text box, stored as text, with the form first | A number input | 00 and 0 differ |
| B7 | Anonymous team and number live in the existing server progress row, found by the ID in localStorage, and move over on sign-up | A second copy in localStorage | One source of truth; same behaviour (A1, A9) |
| B8 | Jersey color -1 means team color and is the new default | Tint over a chosen color | A chosen color must win |

## H2 (fame)
| ID | Decision | Why |
|---|---|---|
| H2a | The derived table is committed as `backend/fame/fame.csv` (about 3,300 rows, no names) | PHASE4_PROMPT asks for a small data file; CLAUDE.md bans data files, so only this derived one is allowed. Raw pageviews stay in `data/raw` (ignored) |
| H2b | A Wikipedia article counts only if `Name (American football)` exists, or the bare name's summary says American football. Players sharing a display name get performance only (`ambiguous-name`) | Never guess a match |
| H2c | Wikimedia refuses a User-Agent with no contact URL. The script uses `FAME_CONTACT` or a placeholder URL, and never the owner's email or repo | Privacy rule |
| H2d | Players without a real photo or under 16 regular-season games have no row | Tiers are for photo-based modes; the app treats no row as "not eligible" |

## H3 (difficulty)
| ID | Decision | Why |
|---|---|---|
| H3a | The pool limits what a round picks or shows, never what is accepted | A real fitting player must stay right |
| H3b | Stat challenges, milestones and wheels are chosen so at least 3 easy-tier players fit; the shown eligible count stays the true count | Easy has famous answers, and the count stays honest (R37) |
| H3c | Easy choices are four names without IDs; the target's ID never leaves the server. The leak test allows exactly those names | The mode needs the names on screen |
| H3d | Grid and Connections widen from easy to medium when the easy pool cannot make a board; Dream Team spins fall back the same way | A 409 is worse than a slightly harder board; logged in the 500-round test output |
| H3e | The saved level is the default the client sends; the server default for a request with no level stays medium | Existing callers and tests keep working |
| H3f | Endless: the chosen level is a ceiling for the ramp, stored as `ceiling` in the run's settings; a run with none climbs to expert as before | Same |
| H3g | Boards filter by the question's difficulty (Endless: by ceiling) | Fairness (R213) |
| H3h | Easy multiple choice keeps three attempts, so guessing wins about 75% of rounds at Easy's lowest multiplier | Accepted: Easy is meant to be easy; revisit to one attempt if the owner finds it too generous |
| H3i | Daily boards ignore the level filter; Grid and Dream Team ignore a sent level while `difficulty` is off | Daily rounds are stored as medium; a flag-off client must not set labels that count toward quests |

## H4 (cards)
| ID | Decision | Why |
|---|---|---|
| H4a | Madden-sourced ratings: schema ready (`rating_source` allows `madden_verified`), blocked pending permission. Only `custom` v1 ships | The plan's rights gate |
| H4b | `cards` and `card_photos` are loaded by ingest from `backend/catalogue/cards.json` and `backend/photos/photos.csv`. Cards are upserted, never deleted, so later inventory rows can point at them | `card_id` is permanent |
| H4c | The file holds rating, attributes and inputs. Stat lines, history and the season table are read from the stored stats at request time and use fixed templates | Facts stay in one place; a stat we do not store (completion %, passer rating, targets, passes defended, attempts) is left out |
| H4d | Catalogue: 338 cards for 295 players (quota per position group by fame, 12 most famous active players also get a Peak Season card). K, P and OL have no stats in our data, so no cards | Plan: about 300, balanced where data allows |
| H4e | Series: a player with a season in 2024 or later gets Base (better of the last two seasons); a retired player is a Legend when the career rates 90 or more, else Peak Season | Documented in game-design.md |
| H4f | Rarity floors were set from the points distribution to give about 15, 25, 30, 20, 10 percent | The first guess made 48% of cards Iconic |
| H4g | Photos: only 34 of 338 cards (30 players) found a freely licensed lead image on Wikipedia, 8 look like action shots (a guess from the file description). The rest use the linked NFL headshot, else a silhouette | Honest coverage; the script is repeatable and caches |
| H4h | Same-name players are skipped by the photo script, never guessed | Accuracy |
| H4i | The foil follows the pointer only; device tilt is not built | Time; noted as a shortcut in the component |
| H4j | The flip control is a real button over the card (click, tap, Enter, F); each face is `aria-hidden` while hidden | Accessibility |
| H5a | Inventory is one row per (player, card) with a quantity, the source of the first copy and its time. Copies after the first only raise the quantity | Simple; H6 adds the immutable coin ledger, and a pack log can be added if copy-level history is wanted | Per-copy rows |
| H5b | Starter grant: 3 Common, 1 Uncommon, 1 Rare (config `STARTER`), different positions where possible, chosen from a seed of the player id, so a replay gives the same cards. A flag in the progress state makes it once only; a browser that already had one does not give the account a second on sign-up | Guaranteed mix without a random reroll | Pack-style random draw |
| H5c | Phase 3 earned cards stay as they were (the `/cards` book, derived from paid answers, nothing deleted). Where the named player also has a catalogue card, that card is added to the inventory with source `earned`, every time the collection opens, never twice | Nobody loses anything; players without a catalogue card keep their old card | Backfill migration |
| H5d | One POST (`/ultimate/collection`) grants, syncs and lists. Filters run in the browser on the list (a few hundred rows at most) | One round trip; the server still decides what is owned | Server-side filtering |
| H6a | Coins are 20% of the XP paid for a round, written to an append-only `wallet_ledger`; the balance is always the sum of rows (no stored balance). Unique (player, reason, ref) stops a second payment for one round | Reuses the XP caps and difficulty scaling; nothing to drift | A separate coin formula |
| H6b | A purchase is one transaction under the player's row lock: opening row (idempotency key), ledger debit, card grant. Any failure rolls all three back; a repeated key returns the first cards and charges nothing | Atomic and replay-safe | Two-step reserve and confirm |
| H6c | The first card of a pack is the guaranteed one, drawn from the odds restricted to its minimum; the rest use the full odds. Both rows are shown before purchase and tested over 20,000 packs | The published odds are then exactly what is drawn | Redraw if no card qualifies |
| H6d | Coins are only earned while flag `packs` is on; sign-up import moves the ledger and openings with the progress | Flag-off app is unchanged | |
| H7a | Duplicate rule: explicit conversion of copies beyond the first into training points, per rarity. Nothing converts on its own, so no card is silently discarded and duplicates stay visible (R225) | Matches "never silently discarded" | Auto-convert on grant |
| H7b | Training points are a number in the player's progress state (changed under the row lock); coins stay in the ledger. Upgrade level is a column on the inventory row (migration 0012, additive) | One new column, no new table | A second ledger |
| H7c | Upgrades name the target level; a stale or repeated request gets 409. Goals pay through unique ledger refs (`levels-k`) and pack openings (`goal-unique-k`), settled when the collection opens or an upgrade finishes | Replay-safe, pay once | |
| H8a | The squad is eight named slots (QB, WR1, WR2, RB1, RB2, FLEX, TE, DEF) that reuse the Dream Team `SLOTS`, so one rule says what each accepts. It is saved in the player's progress state (no migration) and the server rechecks ownership and position on every read of the overall | No new table; one source for slot rules | A squads table |
| H8b | Saving is a POST (the site proxy only forwards GET and POST). Empty slots count as 0 in the overall | Proxy limit | PUT |
| H8c | "Start from my best Dream Team" only proposes cards (the owned card of each picked player with the highest shown rating); nothing is saved until the player saves | Matches "starting point only if owned" | Auto-save |
| H8d | The share image is a PNG drawn on a canvas with system fonts, eight plain cards and the fan-project line; no photos, logos or team colours | Rights rules | |
| H9a | Lighthouse performance on a local production build (mobile profile, 2026-12-21). Before: home 75 (layout shift 0.98), Who 95, Hall 90, Grid 100, Dream Team 99, Ultimate 94, Collection 94. After: home 99 (layout shift 0.05), Who 94, Hall 86, Grid 73*, Dream Team 72*, Ultimate 69*, Collection 67*, Packs 81, Squad 68*. *These show 1.6 to 2 s of "unattributable" blocking time that comes and goes between runs of the same code (main-thread scripting stays under 400 ms) and did not appear in the first run; I could not tie it to a change, so the table is not a clean improvement except for the home page. Only the home page fix is kept: the hub and HUD space is held while the server answers, which removed its layout shift | Honest numbers; the live site needs a recheck | |
| H9b | 360 px: tighter spacing, a smaller photo and wheel; the first answer box now starts above the score bar in Who's that player? (582 px of 682) and Career Detective (669). The Dream Team spin draft on a phone now moves the board drawing below the lineup list, shows the lineup in two columns and puts the answer box right under a smaller wheel (box bottom at 635 of 682); the page is still about 1,200 px tall because the eight slots follow | Time | |
| H9c | Packs odds table sits in a keyboard-scrollable region, which removed a 77 px sideways overflow at 360 px | Accessibility | |
