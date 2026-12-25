# Image sources

No player photo is stored or committed. The browser loads it from the source and shows a drawing when it cannot.

| Image | Source | Licence and credit rule | Fallback |
|---|---|---|---|
| Free player photo | Wikimedia Commons, found by `python -m photos` through the Wikimedia APIs; URL, author, licence and file page are kept in `backend/photos/photos.csv` | Kept only when `backend/photos/licenses.py` accepts the licence as free and an author is named. The card back shows author and licence, linked to the file page; the Collection lists credits under "Photo credits" | NFL headshot; if a link is broken, the drawing |
| Headshot | URL in the nflverse player data, served by the NFL | nflverse grants no redistribution right: hotlink for display only, never download, store or republish, remove if the owner of the rights objects. The card back names the host | Drawn silhouette |
| Silhouette, helmet, crests, mascot parts, icons, pack foil | Drawn in this repository (SVG and CSS) | Original work. No team or league logo is used | Not needed |
| `docs/screenshots/` | Screenshots of the app itself | To be retaken for v1.7.0 with made-up players only (R962); the present ones have not been checked | Not needed |

A picture that names an answer is sent only after the reveal, except where the picture is the question: Who's That Player and the last clue of Career Detective.

To take a free photo down, delete its row in `backend/photos/photos.csv` and in the `card_photos` table, and set the
player to `null` in `data/raw/photos_cache.json`, or the next `python -m photos` adds it back. To take a headshot down,
set the player's `headshot_url` to null; the next ingest restores it, so it needs a block list if a request arrives.
