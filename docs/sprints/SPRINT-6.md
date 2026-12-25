# Sprint 6: First session and measurement (M7)

**Goal:** a new player finishes a rewarding first session, and the owner can see totals without watching anyone.
**Scope:** R860-R862.
**Definition of Ready:** acceptance criteria in SPEC.md; hub, round summary and pack reveal already exist. Met.
**Definition of Done:** new-player playthrough passes on desktop and phone; only aggregates stored; full gate green. Met.

## Review
Demoed locally at 360 px and 1440 px (qa-output/shots/m7-*.png): hub with "Start here", the first reward, the pack reveal.
- The hub points at Play, the reward says what XP and coins are for, and the pack reveal links back to the hub.
- `python -m report` prints the funnel and reward loop; migration 0018 adds the only new table (day, event, count).
- docs/PLAYTEST.md: five-player protocol.

Limits: no measurement baseline exists yet, so there are no targets; a guest who never signs up is one player per browser.

## Retrospective
- **Keep:** computing from existing rows and adding counters only for what they cannot tell.
- **Change:** the first playthrough answered faster than a person, so it was paid nothing and still looked plausible.
- **Process:** read the gate's end-to-end result, not only the first half of its output.
