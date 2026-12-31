# Image sources

The only photo source is the headshot link in the nflverse player data. No player photo is stored or committed: the
browser loads it from the source, and shows a drawn silhouette when there is none.

| Image | Source | Licence and credit rule | Fallback |
|---|---|---|---|
| Headshot | URL in the nflverse player data, served by the NFL | nflverse grants no redistribution right: hotlink for display only, never download, store or republish, remove if the owner of the rights objects. The card back names the host | Drawn silhouette |
| Silhouette, helmet, crests, mascot parts, icons, pack foil | Drawn in this repository (SVG and CSS) | Original work. No team or league logo is used | Not needed |
| `docs/screenshots/` | Screenshots of the app itself | Retaken from the made-up test league (R962) | Not needed |

A picture that names an answer is sent only after the reveal, except where the picture is the question: Who's That Player
and the last clue of Career Detective. `backend/app/nfl/pictures.py` chooses the picture; a link is matched by player id.
A broken link shows the silhouette at once, without moving the layout, and is tried once more.

To take a headshot down, set the player's `headshot_url` to null; the next ingest restores it, so it needs a block list
if a request arrives.

Up to v1.8.0 a free Wikimedia Commons portrait filled some gaps. v1.9.0 removed it: the next `python -m ingest` empties
the `card_photos` table (the table stays, unused).

## Coverage of the card catalogue (538 cards, local data of 2026-12-31)

| Rarity | Cards | With a headshot |
|---|---|---|
| Common | 73 | 60 (82%) |
| Uncommon | 144 | 121 (84%) |
| Rare | 152 | 123 (81%) |
| Elite | 119 | 83 (70%) |
| Iconic | 50 | 38 (76%) |
| All cards | 538 | 425 (79%) |

v1.8.0 showed a picture on 474 cards (88%); the 49 extra were Commons portraits.

## Players with a card and no headshot (113)

71 last played 2010-2016, 31 in 2009 or earlier, 11 since 2017. The NFL serves a generic helmet for them, which ingestion
detects and drops. The gaps are not filled from any other source.

A.J. Hawk (LB, 2015); Aaron Glenn (DB, 2008); Aaron Hernandez (TE, 2012); Aaron Smith (DL, 2011); Adrian Peterson (RB, 2009); Ahmad Brooks (LB, 2017); Al Harris (DB, 2011); Alex Brown (DL, 2010); Andre Carter (DL, 2013); Andre Davis (WR, 2009); Andre Johnson (WR, 2016); Anquan Boldin (WR, 2016); Antonio Gates (TE, 2018); Antonio Smith (DL, 2016); Antwaan Randle El (WR, 2010); Brad Smith (WR, 2014); Brady Quinn (QB, 2012); Brian Griese (QB, 2008); Brian Mitchell (RB, 2003); Calvin Johnson (WR, 2015); Carson Palmer (QB, 2017); Chad Johnson (WR, 2011); Charles Johnson (DL, 2017); Charles Woodson (DB, 2015); Chris Clemons (DL, 2015); Chris Johnson (RB, 2017); Clinton Portis (RB, 2010); D.J. Williams (LB, 2014); Dan Campbell (TE, 2008); Darren Sharper (DB, 2010); Daryl Smith (LB, 2016); Daunte Culpepper (QB, 2009); DeMarcus Ware (LB, 2016); DeMeco Ryans (LB, 2015); Devin Hester (WR, 2016); Doug Flutie (QB, 2005); Ed McCaffrey (WR, 2003); Eddie George (RB, 2004); Edgerrin James (RB, 2009); Greg Jennings (WR, 2015); Greg Jones (RB, 2013); Greg Lewis (WR, 2010); Hines Ward (WR, 2011); Isaac Bruce (WR, 2009); Jacoby Jones (WR, 2015); Jamaal Charles (RB, 2018); James Hall (DL, 2011); James Harrison (LB, 2017); James Jones (WR, 2015); Jay Cutler (QB, 2017); Jeff Garcia (QB, 2009); Jeremy Shockey (TE, 2011); Jimmy Smith (WR, 2005); Joe Horn (WR, 2007); John Henderson (DL, 2011); Jon Kitna (QB, 2011); Jordan Cameron (TE, 2016); Justin Smith (DL, 2014); Kevin Johnson (WR, 2005); Kevin Williams (DL, 2015); Keyshawn Johnson (WR, 2006); Kordell Stewart (QB, 2005); Lorenzo Neal (RB, 2008); Mario Williams (DL, 2016); Marion Barber (RB, 2011); Mark Clayton (WR, 2011); Mark Sanchez (QB, 2018); Martellus Bennett (TE, 2017); Maurice Jones-Drew (RB, 2014); Michael Bennett (RB, 2010); Michael Griffin (DB, 2016); Michael Pittman (RB, 2008); Mike Alstott (RB, 2006); Mike Thomas (WR, 2012); Mike Vick (QB, 2015); Mike Vrabel (LB, 2010); Mike Williams (WR, 2014); Nate Burleson (WR, 2013); Nnamdi Asomugha (DB, 2013); Pat Williams (DL, 2010); Plaxico Burress (WR, 2012); Ray Rice (RB, 2013); Reggie Bush (RB, 2016); Reggie Wayne (WR, 2014); Ricky Williams (RB, 2011); Rod Smith (WR, 2006); Ronnie Brown (RB, 2014); Roy Williams (WR, 2011); Ryan Clark (DB, 2014); Shaun Alexander (RB, 2008); Steve Johnson (WR, 2015); Steve Smith (WR, 2016); Steven Jackson (RB, 2015); T.J. Houshmandzadeh (WR, 2011); Takeo Spikes (LB, 2012); Terry Jackson (RB, 2005); Thomas Jones (RB, 2011); Tiki Barber (RB, 2006); Tony Romo (QB, 2016); Tony Stewart (TE, 2009); Torry Holt (WR, 2009); Trent Green (QB, 2008); Troy Polamalu (DB, 2014); Vince Wilfork (DL, 2016); Vince Young (QB, 2011); Warrick Dunn (RB, 2008); Wes Welker (WR, 2015); Will Smith (LB, 2012); Willie Parker (RB, 2009); Willis McGahee (RB, 2013); Zach Miller (TE, 2014); Zach Miller (TE, 2017); Zach Thomas (LB, 2008).
