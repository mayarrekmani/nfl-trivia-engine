# Bugs and edge cases (HU-105)

Local sweep of every mode (double-click, reload, back, offline) plus the 24 checks against the live site on 2026-12-25 with one throwaway account, deleted afterwards (re-login refused). Full output: `qa-output/QA7-REPORT.md` (not committed). QA7_PROMPT.md is not in the project folder; the checks are the ones derived from QA6_PROMPT.md.

No exploit, leak or 5xx. Nothing that exposes data or blocks the site, so nothing was hot-fixed.

| # | Bug | Repro | Severity |
|---|---|---|---|
| B1 | Endless run is lost on reload | Start a run, reload: setup screen | P1 |
| B2 | Grid and Dream Team draft are lost on reload | Start, reload | P2 |
| B3 | Offline error without a retry button | Grid, Connections, Endless, Dream Team: go offline, press Start | P1 |
| B4 | Single rounds (Who, Roulette, Detective) return to setup on reload | Start, reload. The round is ended when the next starts | P3 |
| B5 | Quest bars look full at zero | Open the hub | P2 |
| B6 | Paid pack reveal cannot be recovered after a reload | Buy, lose the connection, reload. Cards are in the collection | P2 |
| B7 | Daily ties can award more than three prize packs | Code: `boards.winners` uses `rank()` | P1 |
| B8 | Offline with a run already on screen shows no start or retry | `/daily`, go offline | P3 |

Not covered live: a full season, a finished campaign battle (the script stopped at card choice; e2e covers it), the daily prize. Network throttling was not scripted; offline was.
