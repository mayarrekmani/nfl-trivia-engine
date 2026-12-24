"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Boards from "@/components/Boards";
import History from "@/components/History";
import Trophies from "@/components/match/Trophies";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { api, type Lineup, type OwnedCard, type SeasonView, type Trophy } from "@/lib/api";
import { useArcade } from "@/lib/arcade";
import { useMeta } from "@/lib/useMeta";

const MODES: Record<string, string> = {
  player_identification: "Who's That Player", statistical_roulette: "Statistical Roulette", random_generator: "NFL Roulette (retired)",
  grid: "Grid", career_detective: "Career Detective", dream_team: "Dream Team", endless: "Endless", connections: "Connections",
  milestone: "Milestones", daily: "Daily Challenge",
};
// the catalogue rarities, the same ones the reward screen and Collection use
const RARITY_ORDER = ["Iconic", "Elite", "Rare", "Uncommon", "Common"];

function Records() {
  const { progress: p } = useArcade();
  const features = useMeta()?.features;
  const has = (f: string) => !!features?.includes(f);
  const [lineups, setLineups] = useState<Lineup[]>([]);
  const [owned, setOwned] = useState<OwnedCard[]>([]);
  const [trophies, setTrophies] = useState<Trophy[]>([]);
  const arcade = has("arcade"), cards = arcade && has("ultimate"), quests = arcade && has("quests");
  useEffect(() => { if (arcade) api.lineups().then(setLineups, () => {}); }, [arcade]);
  useEffect(() => { if (cards) api.collection().then((b) => setOwned(b.cards), () => {}); }, [cards]);
  useEffect(() => { if (quests) api.trophies().then(setTrophies, () => {}); }, [quests]);

  const [seasons, setSeasons] = useState<SeasonView["history"]>([]);
  const season = arcade && has("season");
  useEffect(() => { if (season) api.season().then((v) => setSeasons(v.history), () => {}); }, [season]);

  if (!p) return <Skeleton lines={5} />;
  const modes = Object.entries(p.modes);
  const rarest = [...owned].sort((a, b) => RARITY_ORDER.indexOf(a.rarity) - RARITY_ORDER.indexOf(b.rarity) || b.rating - a.rating).slice(0, 4);
  // the rarest earned first; unknown rarity sorts last
  const top = trophies.filter((t) => t.earned).sort((a, b) => (a.rarity ?? 101) - (b.rarity ?? 101)).slice(0, 6);

  return (
      <div className="stack">
        <section>
          <h2>Your records</h2>
          {modes.length === 0 ? <p>No records yet. <Link href="/">Play a round</Link> to set one.</p> : (
            <TableWrap label="Your records"><table>
              <thead><tr><th scope="col">Mode</th><th scope="col" className="n">Rounds</th><th scope="col" className="n">Correct</th><th scope="col" className="n">Best XP</th><th scope="col" className="n">Best run</th></tr></thead>
              <tbody>{modes.map(([k, m]) => (
                <tr key={k}><th scope="row">{MODES[k] ?? k}</th><td className="n">{m.rounds}</td><td className="n">{m.correct}</td><td className="n">{m.best_xp}</td><td className="n">{m.best_streak}</td></tr>
              ))}</tbody>
            </table></TableWrap>
          )}
        </section>
        <Trophies history={seasons} />
        {lineups.length > 0 && (
          <section className="card stack" aria-labelledby="line-h">
            <h2 id="line-h">Best Dream Teams</h2>
            <ol className="stack">{lineups.map((l, i) => (
              <li key={i}><strong className="num">{l.grade}, {l.percent}%</strong> <span className="small">{l.players.join(", ")}</span></li>
            ))}</ol>
          </section>
        )}
        {rarest.length > 0 && (
          <section aria-labelledby="rare-h"><h2 id="rare-h">Rarest cards</h2>
            <ul className="utiles">{rarest.map((c) => (
              <li key={c.card_id} className="utile"><b>{c.rating}</b> {c.display_name} <span className="small">{c.position}, {c.rarity}, {c.series}</span></li>
            ))}</ul></section>
        )}
        {top.length > 0 && (
          <section className="card stack" aria-labelledby="ach-h">
            <h2 id="ach-h">Top achievements</h2>
            <ul className="trophies">{top.map((t) => (
              <li key={t.title} className="got"><strong>{t.title}</strong><span className="small">{t.text}</span></li>
            ))}</ul>
          </section>
        )}
        {has("accounts") && <section aria-labelledby="board-h"><h2 id="board-h">Leaderboards</h2><Boards /></section>}
      </div>
  );
}

const TABS = [["records", "Records"], ["history", "History"]] as const;

/** Records and History on one page. Without the arcade there are no records, only History. */
export default function Hall() {
  const features = useMeta()?.features;
  const [tab, setTab] = useState<(typeof TABS)[number][0]>("records");
  useEffect(() => { if (new URLSearchParams(window.location.search).get("tab") === "history") setTab("history"); }, []); // eslint-disable-line react-hooks/set-state-in-effect
  if (!features) return <Skeleton lines={5} />;
  if (!features.includes("arcade")) return <><h1>History</h1><History /></>;
  const move = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const next = tab === "records" ? "history" : "records";
    setTab(next);
    e.currentTarget.querySelector<HTMLElement>(`#tab-${next}`)?.focus();
  };
  return (
    <>
      <h1>Hall of Fame</h1>
      <div className="tabs" role="tablist" aria-label="Hall of Fame" onKeyDown={move}>
        {TABS.map(([key, title]) => (
          <button key={key} id={`tab-${key}`} type="button" role="tab" aria-selected={tab === key} aria-controls="hall-panel" tabIndex={tab === key ? 0 : -1} onClick={() => setTab(key)}>{title}</button>
        ))}
      </div>
      <div id="hall-panel" role="tabpanel" aria-labelledby={`tab-${tab}`}>{tab === "records" ? <Records /> : <History />}</div>
    </>
  );
}
