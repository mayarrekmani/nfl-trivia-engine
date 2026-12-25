# Iteration 4 (N3): Rewards and Collection

**Sprint goal:** unlocking a card feels rewarding and trustworthy.

| ID | Estimate | Backlog bugs |
|---|---|---|
| HU-401 | 5 | |
| HU-402 | 3 | |
| HU-403 | 3 | B6 |
| HU-404 | 3 | |
| HU-405 | 3 | |
| HU-406 | 3 | |
| HU-407 | 3 | |

**Definition of Ready:** stories and criteria in the GitHub issues; estimated; most of it already exists (N0 audit).

**Definition of Done:** see "Evidence". No database change, so no backup or rollback note.

## Evidence
| ID | Evidence |
|---|---|
| HU-401 | `test_ledger.py`: parallel purchases, every account's balance against its ledger and its purchases |
| HU-402 | Already built: `test_packs.py` R231, `packs.spec.ts` (odds, shortfall); numbers in `engine/tuning.py` |
| HU-403 | `test_ledger.py` R933, `packs.spec.ts` R933 (reply lost after the charge: offered again, charged once) |
| HU-404 | Already built: `packs.spec.ts` R830 R831 (skip, NEW and duplicate marks) |
| HU-405 | Already built: `flip.spec.ts`, `ultimate.spec.ts` |
| HU-406 | Team filter and sort added: `album.spec.ts` R936 |
| HU-407 | docs/game-design.md "Card stats", docs/balance.md, `test_card_balance.py` |
| Images | docs/image-sources.md |

## Review
Demo: buy a pack with the network cut just after the request, reload, press "Show its cards"; in the Collection filter by a team and sort by name.

## Retrospective
- Keep: audit first; five of seven stories needed tests, not code.
- Change: "status below 500" is not "nothing happened": a lost reply erased the key of a paid pack.
- Improvement: a test for a money call drops the reply, not only the request.
- Reviewer pass also found a docs claim that was not yet true and a reconciliation check that could not fail; fixed.

## Needs owner approval
Nothing.

## Handoff to Iteration 5
The Daily still resets on New York time and `boards.winners` can share more than three prizes (B7); level gifts are paid without a claim.
