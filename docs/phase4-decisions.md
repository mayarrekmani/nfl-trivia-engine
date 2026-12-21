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
