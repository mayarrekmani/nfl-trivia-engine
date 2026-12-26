# Phase 9 retrospective

## What worked
- Closing existing features with evidence instead of rebuilding them.
- A separate reviewer pass per milestone: it found a retry that resent an action, a lost pack-recovery key, a silent
  battle level reward and a deleted account's name kept in battle history.
- Tests with a simulated clock for the daily reset and prize.

## What did not
- Browser tests that press a key before a button is enabled failed CI three times.
- Two "flaky" tests were real bugs: keeping a wheel could fail, and a Classic Dream Team control was too small.
- The first balance table was simulated on made-up stats and hid how strong choosing a card is.
- The local database was older than the committed card catalogue, which nearly produced a wrong tuning.

## Next time
- Treat a test that fails twice as a bug until shown otherwise.
- Simulate balance on the committed data only.
- Wait for the button, then press the key.

## Handoff
Owner: docs/DEPLOY-STEPS.md section M, then docs/PLAYTEST.md and `python -m report`. Open items: docs/backlog.md.
