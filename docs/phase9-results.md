# Phase 9 results

Baselines are in docs/audit/baseline.md (live v1.6.0). "After" values are measured on a local build and are not the same machine or network, so read them as direction, not proof.

## N1 Game Foundation
| Measure | Before (live, median) | After (local) |
|---|---|---|
| Home layout shift, 360 px | 0.208 | 0.031 |
| Home layout shift, 1280 px | 0.055 | 0.027 |
| Home height, 360 px | 4043 px | 3777 px |
| Controls under 44 px, all screens | several per screen | 0 (responsive.spec.ts) |
| Taps from home to a question | 1 (random mode) | 1 (Endless) |
| Home bytes | 343 to 394 KiB | about the same: not improved, the weight is framework code and fonts |
