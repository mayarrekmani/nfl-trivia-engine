# Design: NFL Trivia Engine

## Direction: the broadcast truck
The app looks like a live game broadcast graphics package: chyron bars with slanted ends, a scorebug, and one yellow "first-down line" that is the only recurring ornament. It is unofficial. No shield, no team logos or colors as decoration, no league wording ("NFL" appears only as a descriptive word in the title, followed by "unofficial fan project" in the footer). Team names are plain text with a 3-letter code.
The one memorable element: the **first-down line**, a 4px accent rule that draws across the top of the challenge card, and doubles as the timer track and the progress rule.

## Audience and tone
Casual fans want to feel clever fast; hardcore fans want precise stat rules. Voice: a play-by-play announcer who stays out of the way. Sentence case, active verbs, short. Errors say what happened and what to do; they never apologize.
- Modes: "Who's that player?", "Statistical Roulette", "NFL Roulette".
- NFL Roulette was retired in v1.3.1 (R329); its wheel design below is history.
- Prompt: "Name a player with 4,000+ career passing yards who played for the Steelers." Reference: "Ben Roethlisberger is excluded."
- Correct: "Good. +150, streak x3." Duplicate: "Already counted. No points, streak kept." Unknown: "No player by that name. Try the full name; no attempt used."
- Wrong: "Not this player. 2 attempts left." Expired: "Time. The round is over."
- Empty list: "No answers yet. Type a name above." Error: "Could not reach the game server. Check it is running, then retry." Loading: "Spinning up the next play".
- Buttons: "Spin", "Reroll team", "Submit answer", "Give up", "Next round", "Play again". Keep names identical across the flow.

## Fonts (self-hosted via next/font/google, OFL; no runtime request)
- Display: **Big Shoulders Display** 700/800, for headings, numerals, wheel labels, chyron text. Tracking +0.01em, uppercase only for the 3-letter team code.
- Text: **Public Sans** variable 400/600/700, for body, inputs, buttons. `font-variant-numeric: tabular-nums` on all scores and timers.
- `display: swap`, fallbacks `system-ui`/`Impact, sans-serif`. Expose `--font-display`, `--font-text`.

## Type scale (rem, 1rem=16px; fluid `clamp` for the top three)
| Token | Size / line | Use |
|---|---|---|
| `--t-hero` | clamp(2.5, 7vw, 5) / 0.95 | prompt number, score |
| `--t-h1` | clamp(2, 4vw, 3) / 1.0 | page title |
| `--t-h2` | clamp(1.5, 2.4vw, 2) / 1.1 | section, challenge prompt |
| `--t-h3` | 1.25 / 1.2 | card titles |
| `--t-body` | 1 / 1.55 | text (max 68ch) |
| `--t-small` | 0.875 / 1.45 | hints, meta |
| `--t-micro` | 0.75 / 1.3 | wheel segment labels only |

## Spacing, shape
Scale (px) `--s-1..8`: 4, 8, 12, 16, 24, 32, 48, 72. Page gutter 16 (360), 32 (768+), max content width 1200 (centered in 1920, with the wheel stage 560 max). Radii: `--r-chip: 0` with a 12px slanted cut (`clip-path: polygon(0 0,100% 0,calc(100% - 12px) 100%,0 100%)`) for chyron bars and buttons; `--r-card: 4px`; inputs 4px. Borders 2px; elevation by border, not shadows. Min target size 44x44.

## Color tokens (WCAG 2.x ratios computed by script)
Light "day game" is cool chalk with ink navy; dark "night game" is deep navy with the yard-line yellow. Theme follows `prefers-color-scheme`, overridable by `data-theme` on `<html>` (toggle persists in localStorage).
```
:root {                     /* light */
 --bg:#F2F4EF; --surface:#FFFFFF; --ink:#0F1B2D; --muted:#4A5568; --border:#4A5568; --rule:#C9D0C4;
 --accent:#B45309; --on-accent:#FFFFFF; --ok:#166534; --bad:#B91C1C; --focus:#1D4ED8;
 --chyron:#0F1B2D; --on-chyron:#F2F4EF; --yard:#FFC21A; }
[data-theme=dark] {         /* and the prefers-color-scheme: dark media rule */
 --bg:#0B1220; --surface:#141E31; --ink:#EEF2F7; --muted:#A3AFC2; --border:#A3AFC2; --rule:#2C3A52;
 --accent:#FFC21A; --on-accent:#0B1220; --ok:#4ADE80; --bad:#FF8A80; --focus:#7DB2FF;
 --chyron:#EEF2F7; --on-chyron:#0B1220; --yard:#FFC21A; }
```
| Pair | Light | Dark |
|---|---|---|
| ink / bg | 15.61 | 16.65 |
| ink / surface | 17.28 | 14.83 |
| muted / bg | 6.80 | 8.44 |
| muted / surface | 7.53 | 7.52 |
| accent / bg (links, text) | 4.53 | 11.58 |
| accent / surface | 5.02 | 10.31 |
| on-accent / accent (buttons) | 5.02 | 11.58 |
| ok / surface | 7.13 | 9.57 |
| bad / surface | 6.47 | 7.30 |
| focus / bg (ring, needs 3) | 6.05 | 8.63 |
| on-chyron / chyron | 15.61 | 16.65 |
`--rule` is decorative only (1.43 / 1.64) and never carries meaning; controls use `--border` (6.80 / 8.44, above the 3:1 non-text minimum). `--yard` is decoration on the dark chyron and never text on light. Result state is never color alone: an icon and a word always accompany `--ok`/`--bad`.

## Layout
Header: chyron bar (wordmark left, mode nav, theme toggle). Footer: data credit (nflverse), "Unofficial fan project", release date from `/meta`. Scoreboard is a sticky scorebug.
- **360**: single column; scorebug fixed bottom (56px high: score, streak, timer); wheel 100% width (max 320); answer input full width, sticky above the scorebug when focused; answer list stacks; mode nav becomes a menu button (a `<details>` disclosure).
- **768**: one column 640 max for play; scorebug moves to top under the header; challenge card and wheel stack; reveal tables get 2 columns.
- **1440**: two columns (7fr/5fr): challenge card, input and answers left; wheel stage and scorebug right; reveal full width below.
- **1920**: same grid, content centered at 1200, side areas are `--bg`. Type uses the fluid maximums; nothing else scales.
Every view has loading (skeleton bars in `--rule`, `aria-busy`), empty and error (`role=alert`, with a "Try again" button) states (R39).

## Components
**Wheel** (SVG, 6 on NFL Roulette, one per factor: team, player, position, season, category, difficulty; a single wheel in Statistical Roulette). Segments alternate `--surface`/`--rule` with `--ink` labels; pointer is a `--yard` wedge at the top. Under 480px the six wheels become a vertical list of six chyron rows, each showing the current value and a "Reroll" button; the spin animates the value strip instead of a disc. States: idle; spinning (`aria-busy`, buttons disabled); landed (value row gets a 2px accent border); locked (`keep`, lock icon, aria-pressed); focus (3px `--focus` ring, 2px offset); loading (grey placeholder disc); error ("No valid combination. Reroll another wheel."); empty never shown (invalid combinations are never offered).
**Challenge card**: `--surface`, 2px `--border`, the first-down line across the top. Content: stat headline in `--t-hero` ("4,000+" with label "career passing yards"), team as chyron chip, rules text, "Excluded: reference player", "N eligible" only for stat modes. States: loading skeleton; error with retry; round-over (line turns `--muted`, "Round over").
**Player card** (Who's that player): 4:5 headshot, `alt="Mystery player headshot"`, never the name; difficulty chip; attempts as 3 pips (filled/empty, text "3 attempts left"). Broken or missing image: replace with an inline SVG silhouette on `--rule`, text "Photo unavailable. You can still guess." and the round stays playable (R6); `onError` swaps once. Loading: a pulsing silhouette block with fixed aspect ratio (no layout shift).
**Answer input**: a combobox (ARIA 1.2 pattern): `role=combobox`, `aria-expanded`, `aria-controls`, `aria-activedescendant`, `aria-autocomplete=list`. Search after 2 characters, 200ms debounce, up to 8 options showing name, position and years only, never a headshot or eligibility. Enter submits the highlighted option (by `player_id`) or the typed text. States: default; focus (ring); loading (small spinner, "Searching"); no results ("No players match. Submit the text anyway."); error ("Search is down. You can still submit your answer."); disabled when the round ends or while submitting; invalid under 2 characters. 16px minimum font to stop iOS zoom.
**Timer**: numeric `m:ss` in display font plus a draining first-down line; countdown runs from the server's `ends_at - server_now` offset (never the client clock). Under 10s the number turns `--bad` and gets a clock icon. Before `starts_at` it reads "Starts in 4". Expired: "Time".
**Scoreboard** (scorebug): score, streak (flame icon), correct/attempts, difficulty multiplier; points awarded show as "+150" with the formula in a `title`-free, visible detail line ("100 x 1.5, streak +10%"). Empty: all zeros with "Start a round".
**Answer list**: `<ol>` of accepted answers (name, value, team-played-for, points) with a check icon, newest first; rejected tries in a separate muted list with an x icon and reason. Empty: "No answers yet. Type a name above."
**Round-end reveal**: appears in place of the input; sections: result summary, "Your answers", then "Best answers" (top 25 by value, plus "of {eligible_count}") as a table with a caption; player identification shows the full player card (name, position, teams, span, key stats) beside the headshot. Buttons: "Next round", "Play again". Loading while `/game/reveal` is pending; error offers retry (idempotent).

## Motion
Durations: 120ms feedback, 240ms state, 1.2 to 2.4s for the spin. Easing `cubic-bezier(.2,.8,.2,1)`; the spin uses a decelerating ease-out with 4 to 6 turns, ending exactly on the server's pick (the result is known before animation starts).
- Wheel spin: rotate disc; the value strip variant scrolls. Reduced motion: no rotation, the new value cross-fades over 120ms, or swaps instantly.
- First-down line: draws left to right in 600ms on a new challenge (the one orchestrated moment). Reduced motion: appears full.
- Correct: the "+150" chip slides up 8px and fades in; wrong: input border flashes `--bad` once and a 2-step 4px horizontal shake (160ms). Reduced motion: border color change only, no shake or slide.
- Timer drain is a width transition by `requestAnimationFrame`; with reduced motion it updates once per second in steps.
- Reveal rows stagger 30ms each, max 10. Reduced motion: none.
Implement one `@media (prefers-reduced-motion: reduce)` block that sets `--dur: 0.01ms` and disables the above; JS reads `matchMedia` for the spin.

## Icons
Inline SVG, 24px grid, 2px stroke, `stroke-linecap:round`, `stroke-linejoin:round`, `fill:none`, `currentColor`; no icon font or library. Needed: check, x, clock, flame, lock, reroll, user-silhouette, chevron, sun/moon, warning, spinner. Decorative icons `aria-hidden`; icon-only buttons get `aria-label`.

## Keyboard and screen readers
- Order follows reading order: header, mode, challenge, input, answers, scorebug. Skip link "Skip to the game" first. One `<h1>` per view, `<main>` landmark.
- Focus: 3px `--focus` outline, 2px offset, on all interactive elements (`:focus-visible`), never removed; inside dark chyrons use `--yard`.
- Wheel: Space/Enter on a wheel's Spin/Reroll; L toggles lock when focused on a wheel; all functions have buttons, none are mouse-only. Input: Up/Down move the highlight, Enter selects, Esc closes, Tab leaves. After a result, focus stays in the input; after the round ends, focus moves to the reveal heading (`tabindex=-1`).
- Live regions (always mounted, content swapped): `role=status aria-live=polite` for validation results ("Correct: Name. 150 points."), challenge changes ("New challenge: ...") and the scorebug; `role=alert` for errors. Timer: visual updates never announced each second; a polite region announces "30 seconds left", "10 seconds left", "Time" only; the numeric display is `aria-hidden` with an adjacent `<span class=sr-only>`; a `<progress>`-free line is decorative.
- The headshot has only the neutral alt text; option lists carry `aria-posinset`/`aria-setsize`; tables use `<caption>` and `<th scope>`.
- Zoom to 200% and 320px reflow must work; text spacing overrides must not clip; hit areas at least 44px; no content depends on hover.

## Arcade layer (Phase 3)
Same broadcast truck, now with a game on top. Tokens, fonts and the first-down line stay.
- **HUD**: a chyron strip under the header: avatar chip, level and title, XP bar (yard-yellow fill on `--rule`, numbers in the display font), streak flame, lives when a mode has them.
- **Banners**: full-width slanted chyron that wipes in, 900 ms, never blocks input: "TOUCHDOWN!" (correct), "PICK SIX!" (streak of 5), "FUMBLE!" (wrong), "TWO-MINUTE WARNING" (10 s left), "LEVEL UP!".
- **Reward panel**: XP counts up, bar fills, streak and next unlock, one big "Next" button with focus.
- **Big moments**: 300 ms screen shake; canvas confetti on level-up and perfect rounds.
- **Reduced motion**: banners appear and fade, numbers show their final value, no shake or confetti; text and sound still carry the feedback.
- **Toggles**: sound and haptics in the header, remembered.
