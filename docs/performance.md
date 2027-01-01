# First-impression speed (v1.9.0)

Measured by `frontend/e2e/perf.spec.ts`: local production build, Chromium at 360 px, CPU slowed 4x, 150 ms latency,
1.6 Mbps down. First visit with a new browser, the API awake. "Before" is the code before this milestone, one run each;
"after" one run each, so read the times as rough. CI fails if a page passes its budget.

| Page | First paint | Largest paint | Layout shift | KiB | Requests |
|---|---|---|---|---|---|
| Home before | 912 ms | 4156 ms | 0.065 | 334 | 64 |
| Home after | 988 ms | 2504 ms | 0.030 | 286 | 50 |
| Play before | 892 ms | 892 ms | 0.017 | 287 | 39 |
| Play after | 916 ms | 916 ms | 0.017 | 264 | 29 |
| Roll Call before | 868 ms | 2448 ms | 0.001 | 289 | 38 |
| Roll Call after | 908 ms | 2628 ms | 0.000 | 257 | 27 |
| Pack opening before | 904 ms | 2620 ms | 0.073 | 301 | 52 |
| Pack opening after | 896 ms | 2812 ms | 0.067 | 276 | 40 |

Budgets (first paint, largest paint, shift, KiB, requests): home 5 s, 8 s, 0.1, 380, 60; Play and Roll Call 5 s, 8 s,
0.1, 350, 36 (Play) and 34 (Roll Call); pack 5 s, 8 s, 0.1, 350, 46. Times are loose on purpose, because CI machines differ.

## What was changed
- The home tiles and the status bar no longer fetch their pages ahead of a tap (most of the drop in requests). The
  cost: the first tap on one of them loads its code then.
- The server's feature list is asked for once per page load; one part of the page asked for it again.
- Small player pictures ask the image host for 240 px instead of 480 px.

## What the numbers leave out
- Tests replace player pictures with a tiny local one, so headshot bytes are not counted.
- A sleeping server adds up to a minute before content arrives; the loading screen covers that wait.
- The live site, real phones and Lighthouse were not measured here. Phase 8's Lighthouse noise still stands.
- The largest paint on Roll Call and the pack page did not improve: both wait for the API's reply. The pack page's is
  the shop screen before the tap; the opening itself is not timed.
- Fonts (two files, about 63 KiB) and the framework's scripts are now most of the weight; nothing more was cut.
