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
