# Phase 11 decisions

| ID | Decision | Alternative | Why |
|---|---|---|---|
| U1 | Phase 11 requirements are numbered R1101+ | R1000+ as the prompt says | R1000-R1063 are Phase 10 |
| U2 | Tagline "Go for it on every question."; the mark is a sideline down marker showing 4th | Keep the old tagline and huddle mark | The mark matched the old name |
| U3 | The browser key `huddle-howto` keeps its name | Rename it | Never shown; renaming would show the walkthrough again to every visitor |
| U4 | The achievement "No huddle" is now "Two-minute drill" | Keep a football term with the old word | The owner asked for every "Huddle" to go |
| U5 | The wake-up request goes once per page load; moving between pages never resends it | Remember it in the browser session | The free server can sleep again within one tab's life |
| U6 | The loading screen waits for `/health` and the list of modes, and stays at least 0.8 s once shown | Health only | "Finding your game" is then a real step, and it never flashes |
| U7 | A read that fails while the server still counts as asleep is tried once more after it wakes; writes are never repeated | Retry everything | A repeated write could charge or answer twice |
| U8 | `/health` names the newest migration of the deployed code; its one query stays `SELECT 1` | Read the database version table | The request asks for one trivial query |
