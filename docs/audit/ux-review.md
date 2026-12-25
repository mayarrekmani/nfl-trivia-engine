# UX and visual consistency (HU-103)

Severity: S1 blocks, S2 confuses, S3 polish.

| # | Where | Finding | Sev | Recommendation |
|---|---|---|---|---|
| U1 | Hub quests (desktop and phone) | Progress bars at 0 look completely full (dark) | S2 | Style the track; use the same bar as daily goals |
| U2 | Header status strip | `+35`, `0d`, flame `0` are unreadable without a legend | S2 | Words or tooltips; fewer items on phones |
| U3 | Hub | Two progression panels (goals and records; level, stats and quests) repeat each other; phone hub is 4,000 px | S2 | One progression panel; detail on its own page |
| U4 | Setup screens | `select` on Who, Roulette, Detective, Connections; radio group on Grid, Endless, Dream Team for the same choice | S2 | One difficulty picker with a one-line explanation |
| U5 | Setup screens | Start button is full width on Grid and Endless, small elsewhere; panel width and alignment differ per mode | S3 | One question and setup layout |
| U6 | Battles | Disabled "Fight stage 1" reads as a muddy gold button with no reason beside it | S2 | Standard disabled style, reason next to it |
| U7 | Season | Squad builder nested inside a panel inside the page; three buttons of equal weight | S3 | One primary action |
| U8 | Collection | Title "Collection: 0 of 565 cards" plus series counts, coins, training points and seven filters before any card | S2 | Progress bar first, filters collapsed on phones |
| U9 | Profile | 46 controls under 44 px; 9,000 px tall | S2 | Bigger targets, fold trophies |
| U10 | All | Header logo and footer links are under 44 px tall | S3 | Pad them |
| U11 | Daily | "midnight New York time" vs the roadmap's one published reset | S3 | Publish one reset time with a countdown |

Good and kept: type and colour are consistent, focus styles exist, axe checks pass (Lighthouse accessibility 100), navigation highlights the current group.
