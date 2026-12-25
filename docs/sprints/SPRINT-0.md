# Sprint 0: Discovery

**Goal:** know what a new player meets today, and measure it.
**Scope:** R800 (QA, journey, friction list, baseline). No code changes.
**Definition of Ready:** live site reachable; checklist written (PD1); throwaway account rule understood. Met.
**Definition of Done:** QA7-REPORT.md written; docs/phase8-discovery.md has journey, friction and baseline; account deleted. Met.

## Review
Demoed: the new-visitor path at desktop and 360 px. Screenshots are kept locally in qa-output/qa7/ (not committed): home, question, result, packs, opening, collection, every page at both sizes, battle on phone.
Result: 4 checks fail (5 bugs, none a reward exploit or leak). Details in the discovery document.

## Retrospective
- **Keep:** scripted walks that print page text are cheap to rerun for the before and after.
- **Change:** the walk did not finish a full run, season or paid pack; M8 must, locally.
- **Process:** reuse the same scripts against the local build for the M8 comparison.
