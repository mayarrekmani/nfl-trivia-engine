# Sprint 1: Foundation (M2)

**Goal:** Huddle Up feels like one game.
**Scope:** HU-01 hub and player status, HU-02 design system, navigation and states (R810-R812).
**Definition of Ready:** acceptance criteria in SPEC.md, friction list from Sprint 0. Met.
**Definition of Done:** flow works; desktop and 360 px checked; loading, empty and error states; full gate green. Met.

## Review
Demoed locally at 1280x800 and 360x740 (screenshots in qa-output/shots/, not committed): home hub, Who's That Player.
- One primary button (Play, later "Continue playing"); tiles grouped Play, Collect, Compete, two a row on phones.
- Level, XP, coins, daily run and waiting packs on every screen; updates after a purchase.
- Header: three groups instead of 19 links; designed not-found and crash pages; button pressed, hover and loading states; tokens in docs/design-system.md.

Not done: screens were not restyled one by one; they already used the shared card and button classes. Dynamic inline styles (widths, team colours) stay.

## Retrospective
- **Keep:** looking at the 360 px screenshot; it caught a status strip that had wrapped and a hero that pushed Play down.
- **Change:** check the header's width before adding items to it.
- **Process:** run the layout specs alone first; the full gate takes about eight minutes.
