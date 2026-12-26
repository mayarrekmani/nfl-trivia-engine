# Design system

Original, football-inspired, drawn in code. Tokens live in `frontend/app/globals.css`; `docs/design.md` explains the look.

## Tokens
| Kind | Tokens |
|---|---|
| Colour | `--bg --surface --ink --muted --border --rule --accent --on-accent --ok --bad --focus --chyron --on-chyron --yard` (light and dark) |
| Type | `--font-display --font-text`, `--t-hero --t-h1 --t-h2 --t-h3 --t-small` |
| Space | `--s-1` to `--s-8` (4 to 72 px), `--gutter` |
| Shape | `--r-1 --r-2 --r-3`, `--cut` (the slanted button edge), `--shadow-1 --shadow-2` |
| Motion | `--dur-fast` (press, hover), `--dur` (enter), `--ease` |

## Shared components
| Component | Class or file | States |
|---|---|---|
| Button | `.btn` (primary), `.btn.ghost` (secondary), `.btn.quiet` (tertiary); `ButtonLink` for in-app links | hover, focus-visible, pressed, disabled, `aria-busy` spinner |
| Card and panel | `.card`, `.card.over` | first-down line draws in |
| Badge and label | `.badge`, `.chip` | |
| Modal | native `<dialog>` | Escape and backdrop |
| Announcer banner | `.banner` | never takes a click |
| Round end | `Reveal` (verdict) and `arcade/RewardSlot` (summary) | right, wrong, time up, gave up |
| Tabs | `.tabs` with `role="tablist"` | arrow keys |
| Progress | `XpBar`, native `<progress>` | |
| Loading, empty, error | `Skeleton`, `.empty`, `ErrorPanel`, `app/error.tsx`, `app/not-found.tsx` | |
| Navigation | `SiteHeader` | groups Play, Collect, Compete |
| Today's goals and records | `arcade/Today.tsx`, `arcade/Bests.tsx` | claimable, claimed |
| Player status | `arcade/Arcade.tsx`, `arcade/HudStatus.tsx` | level, XP, coins, daily run, packs, gift, streak |

Examples of every state: `/dev/components` on a development build (404 in production).

## Rules
- One primary (`.btn`) action per screen where possible; everything else is `.btn.ghost` or `.btn.quiet`. No text links: another site uses `External`.
- Never say something by colour alone: add an icon or words. Rarity shows pips and its name.
- Targets are at least 44 px. Motion never blocks input, and `prefers-reduced-motion` turns it off.
