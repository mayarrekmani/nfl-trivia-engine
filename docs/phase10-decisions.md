# Phase 10 decisions

| ID | Decision | Alternative | Why |
|---|---|---|---|
| T1 | Phase 10 requirements are numbered R1000+ | R900+ as the prompt says | R900-R962 are Phase 9 |
| T2 | Portraits are matched by the birth date in the Wikipedia article | Name match; Wikidata ids | A namesake cannot pass; Wikidata's query service refuses our automated requests |
| T3 | The portrait list holds only players without a headshot, and is looked at by eye; eight action or crowd shots are refused by id | Keep every lead image | Only those can ever show, and lead images include group and game photos |
| T4 | A round whose question is the photo uses the headshot only | Portraits there too | The portrait's credit line names the player |
| T5 | The `card_photos.action` column stays and is always false | Drop the column | Migrations are additive only |
| T6 | Header, menu, player bar, hub tiles, brand and skip link stay as navigation, not buttons | Make every anchor a `.btn` | They are navigation controls with their own 44 px styles, not text links |
| T7 | A sentence that held a link now has the sentence and a button under or beside it | Keep inline links | The owner wants no text links |
| T8 | One saved squad: changing it drops the saved battle hand, so the hand is the best five again, squad cards first. "Pick my best five" asks for the same | Keep a saved hand beside the squad | The owner wants one source of truth |
| T9 | The hand can still take any owned card, and a battle already open keeps the five it started with | Squad cards only | A squad can be incomplete, and battles never wait for a full one |
| T10 | The squad button is now "Generate my best lineup" on both screens | Two labels | It is one shared component |
| T11 | Double spin keeps its server logic: one request already picks the slot, then a rule that slot can meet, and stores both | A new endpoint with seeded rolls | The pair is possible by construction and a reload reads the stored one |
| T12 | The position wheel turns 0.3 s longer; after a reload the player presses once again and sees the same pair | Show the pair without a spin after a reload | Same behaviour as the single wheel |
| T13 | Roll Call families: each team's yardage leaders, season top tens, 10+ sack seasons, decade leaders, Super Bowl starters by snaps (2012 on) and AP first-team All-Pro | Pro Bowl lists too | No open source checked was complete enough; fewer families rather than guesses |
| T14 | A list with an All-Pro name that cannot be matched is dropped whole; other lists keep the 5% rule | 5% for All-Pro too | An honor list with a name missing is simply wrong |
| T15 | A last name alone counts only when no other player of the list's seasons has it; otherwise the player picks, from the whole pool | Unambiguous within the list | That would reveal who is on the list |
| T16 | Practice pays nothing and is unranked, for the last 30 days | Half rewards | Nothing to farm |
| T17 | One table holds attempts; leaderboards are summed from it | A second daily results table | The same numbers twice can disagree |
| T18 | Correct and wrong sounds play without the announcer banner in Roll Call | Banners as elsewhere | A banner covered the found count while typing |
| T19 | Known limit: a throwaway browser id can give up at once and read today's list before an account plays it ranked | Require sign-in to play | The requirement allows anonymous play |
| T20 | An All-Pro page that parses short at any position is dropped; only finished seasons are listed | Ship what parsed | A missing name tells the player a right answer is wrong |
