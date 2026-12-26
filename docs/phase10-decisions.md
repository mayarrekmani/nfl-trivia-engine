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
