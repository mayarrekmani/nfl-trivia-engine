# Link audit (R1011)

Every anchor and underlined element on every screen, at 1280 and 360 px, for a new player and one with cards.
Regenerate with `AUDIT=1 npx playwright test links --project=desktop` in `frontend/`.

Kinds: **button** is a design-system button; **navigation** is the header, menu, player bar, hub tiles, brand and skip link;
**external** is another site (credits, licences, data source), marked with an icon and "(opens another site)". No text links remain.
A new text link fails CI through the lint rule in `frontend/eslint.config.mjs`.

## Links that only show in some states (all buttons or external)
| Text | Where |
|---|---|
| Back to the hub for your next goal; Open it; Packs | Reward summary after a round |
| Stick them in your album; Go to the hub for your next goal | Pack reveal |
| Claim your Ultimate pack; See the leaderboard; Log in; Daily Connections | Daily run, after it ends |
| Trophy case | Hub, once an achievement is earned |
| Back to the hub | Error and not-found screens |
| Collection | Battles, with a full hand |
| Photo credits (external) | Cards, grid, Dream Team, battles, collection, squad |

## Every screen

| Kind | Element | Text | Goes to | Seen on |
|---|---|---|---|---|
| button | a | Back to the hub | / | /nope |
| button | a | Collection | /collection | /battles |
| button | a | Daily Connections | /connections | /daily |
| button | a | Log in or create an account | /account | /leaderboard /hall |
| button | a | Open a pack | /packs | /season |
| button | a | Open packs | /packs | /battles |
| button | a | Open today's run | /daily | / |
| button | a | Open your first pack! | /packs | / |
| button | a | Open your free Starter pack | /packs | /collection |
| button | a | Play a round | / | /hall |
| button | a | Play a round to earn them | /endless | /packs |
| button | a | Play today's puzzle | /daily | /s/none |
| button | a | See the leaderboard | /leaderboard | /account |
| button | a | Sign in | /account | /battles |
| external | a | nflverse (opens another site) | https://github.com | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | 0 coins | /packs | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | 0#0 Edit profile | /profile | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | 1 pack waiting | /packs | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Account | /account | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Battles | /battles | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Career Detective | /detective | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Career DetectiveWork out the player from clues. Fewer clues, | /detective | / |
| navigation | a | Collection | /collection | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | CollectionYour sticker album of player cards. | /collection | / |
| navigation | a | Connections | /connections | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | ConnectionsFour players share one thing. Find it. | /connections | / |
| navigation | a | Daily Challenge | /daily | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Daily ChallengeToday's run is waiting. | /daily | / |
| navigation | a | Daily ready | /daily | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Dream Team | /dreamteam | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Dream TeamBuild the best lineup you can under one rule. | /dreamteam | / |
| navigation | a | Endless | /endless | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | EndlessPractice: three lives and a mix of every question. | /endless | / |
| navigation | a | Grid | /grid | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | GridFill nine squares with players who meet both the row and | /grid | / |
| navigation | a | Hall of Fame | /hall | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Hall of FameTrophies, records and your best runs. | /hall | / |
| navigation | a | Huddle Up | / | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Leaderboard | /leaderboard | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | LeaderboardSee who is on top. | /leaderboard | / |
| navigation | a | Lv 1 Rookie | / | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Packs | /packs | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | PacksSpend coins and rip open new cards. | /packs | / |
| navigation | a | Play Card battlesStage 1 of 30 | /battles | / |
| navigation | a | Play Season modeStart a season against the whole league. | /season | / |
| navigation | a | Quests 0/3 | / | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Season | /season | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Skip to the game | #game | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Statistical Roulette | /roulette | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Statistical RouletteName players who cleared a statistical l | /roulette | / |
| navigation | a | Who's that player? | /who | / /who /roulette /detective /dreamteam /grid /connections /endless /daily /leaderboard /hall /packs /collection /season /battles /account /profile /s/none /nope |
| navigation | a | Who's that player?Name the player from the headshot in three | /who | / |
