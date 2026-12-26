# Image sources

No player photo is stored or committed. The browser loads it from the source and shows a drawing when it cannot.

| Image | Source | Licence and credit rule | Fallback |
|---|---|---|---|
| Headshot (first choice) | URL in the nflverse player data, served by the NFL | nflverse grants no redistribution right: hotlink for display only, never download, store or republish, remove if the owner of the rights objects. The card back names the host | Free portrait, else the drawn silhouette |
| Free portrait (only when there is no headshot) | Wikimedia Commons, found by `python -m photos` through the Wikimedia APIs; URL, author, licence and file page are kept in `backend/photos/photos.csv` | Kept only when `backend/photos/licenses.py` accepts the licence as free and an author is named. Credited where it shows, linked to the file page; the Collection lists credits under "Photo credits" | Drawn silhouette |
| Silhouette, helmet, crests, mascot parts, icons, pack foil | Drawn in this repository (SVG and CSS) | Original work. No team or league logo is used | Not needed |
| `docs/screenshots/` | Screenshots of the app itself | Retaken for v1.7.0 from the made-up test league (R962) | Not needed |

A picture that names an answer is sent only after the reveal, except where the picture is the question: Who's That Player and the last clue of Career Detective.

To take a free photo down, delete its row in `backend/photos/photos.csv` and in the `card_photos` table, and set the
player to `null` in `data/raw/portraits_cache.json`, or the next `python -m photos` adds it back. To take a headshot down,
set the player's `headshot_url` to null; the next ingest restores it, so it needs a block list if a request arrives.

## Who is matched, and how
- A headshot link comes from the player's own nflverse row, keyed by player id.
- A portrait is taken only from a Wikipedia article that is about a football player and states that player's exact birth date, so a namesake is refused.
- No action shots: a file whose name or description reads like one is skipped, and new portraits are looked at before committing (eight are refused by id).
- A broken link shows the silhouette at once, without moving the layout, and is tried once more.
- Rounds where the photo is the question (Who's That Player, the last Career Detective clue) use the headshot only: a portrait needs a credit line, and the credit names the player.

## Coverage of the card catalogue (538 cards, data of 2026-12-26)
Before: headshot, else one of the 30 earlier Commons photos. After: headshot, else one of the 49 portraits.

| Rarity | Cards | Before | After |
|---|---|---|---|
| Common | 73 | 60 (82%) | 65 (89%) |
| Uncommon | 144 | 121 (84%) | 128 (89%) |
| Rare | 152 | 123 (81%) | 130 (86%) |
| Elite | 119 | 83 (70%) | 105 (88%) |
| Iconic | 50 | 38 (76%) | 46 (92%) |
| All cards | 538 | 425 (79%) | 474 (88%) |

## Still without a photo
64 players: 43 last played 2010-2016, 17 in 2009 or earlier, 4 since 2017; mostly receivers (20), running backs (12) and defensive linemen (12). Examples: Mike Alstott, Torry Holt, Trent Green, Joe Horn.
The NFL serves a generic helmet for them, and Commons has no free portrait that shows only that player (or the article could not be verified).
A reasonable fix: upload or find a freely licensed portrait for the best-known ones on Commons and set it as the article's lead image, then run `python -m photos` again. Guessing from a file name or using a non-free picture is not acceptable.
