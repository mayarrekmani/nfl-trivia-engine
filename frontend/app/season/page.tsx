"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { seasonLine } from "@/components/match/line";
import Pair from "@/components/match/Pair";
import Reveal from "@/components/match/Reveal";
import Trivia from "@/components/match/Trivia";
import { api, ApiError, type Challenge, type Played, type SeasonView } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";

export default function SeasonPage() {
  const features = useMeta()?.features;
  const [view, setView] = useState<SeasonView | null>(null);
  const [question, setQuestion] = useState<Challenge | null>(null);
  const [boosts, setBoosts] = useState<string[]>([]);
  const [played, setPlayed] = useState<Played | null>(null);
  const [note, setNote] = useState("");
  const [sure, setSure] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const working = useRef(false);
  const land = useRef(false); // set by an action that swaps the screen: focus follows it
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { if (land.current && heading.current) { land.current = false; heading.current.focus(); } });

  const act = async (fn: () => Promise<void>) => {
    if (working.current) return;
    working.current = true; setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e as ApiError); }
    finally { working.current = false; setBusy(false); }
  };
  const show = (v: SeasonView) => { setView(v); setQuestion(v.season?.next.trivia?.open ?? null); };
  const load = () => void act(async () => show(await api.season()));
  useEffect(() => { void api.season().then(show, (e: ApiError) => setError(e)); }, []);

  if (features && !features.includes("season")) return <><h1>Season</h1><p>Season mode is not switched on yet.</p></>;
  if (!view) return <div className="stack loading-page"><h1>Season</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</div>;
  if (played) {
    return <><h1>Season</h1><Reveal game={played} onNext={() => { show(played.overview); setPlayed(null); setBoosts([]); window.scrollTo(0, 0); }} /></>;
  }

  const s = view.season;
  const last = view.history.at(-1);
  const autoFill = () => void act(async () => { await api.autoSquad(); show(await api.season()); setNote("Your best cards are in."); });
  const squad = (
    <div className="stack">
      {view.squad.empty > 0 && (
        <p><strong>Warning:</strong> {view.squad.empty} of 8 squad {view.squad.empty === 1 ? "slot is empty and counts" : "slots are empty and count"} as 0 power. Open <Link href="/packs">Packs</Link> to fill them.</p>
      )}
      <div className="row">
        <button type="button" className="btn ghost" onClick={autoFill} disabled={busy}>Auto-fill my best squad</button>
        <Link href="/squad">Edit squad</Link> <Link href="/collection">Collection</Link>
      </div>
      {note && <p role="status">{note}</p>}
    </div>
  );
  const caps = (
    <p className="small muted">
      Season rewards left today: {view.caps.xp.left} of {view.caps.xp.cap} XP, {view.caps.training.left} of {view.caps.training.cap} training points. Coins have no limit; anything above a limit is not paid later.
    </p>
  );

  if (!s) {
    return (
      <>
        <h1>Season</h1>
        {error && <ErrorPanel error={error} />}
        {last && last.status === "finished" && (
          <section className="card stack" aria-label="Season summary">
            <h2>Season {last.number}: {last.wins}-{last.losses}</h2>
            <p>{last.champion ? "Super Bowl champions! Your trophy is in the Hall of Fame." : "The season is over. Upgrade your squad and go again."}</p>
          </section>
        )}
        <div className="card stack">
          <p>17 games against generated teams, then the playoffs with 9 wins. Trivia answers before each game boost your squad.</p>
          {squad}
          <div className="row">
            <button type="button" className="btn" data-next disabled={busy} onClick={() => void act(async () => { land.current = true; show(await api.seasonStart()); setNote(""); })}>
              Start season {(last?.number ?? 0) + 1}
            </button>
          </div>
          {caps}
        </div>
      </>
    );
  }

  const next = s.next;
  const trivia = next.trivia;
  const earned = trivia?.earned ?? 0;
  const chosen = Array.from({ length: earned }, (_, i) => boosts[i] ?? "team");
  const max = 99;
  const ask = () => void act(async () => setQuestion(await api.seasonQuestion()));
  return (
    <>
      <h1>{seasonLine(s)}</h1>
      {error && <ErrorPanel error={error} />}
      <section className="card stack" aria-labelledby="next-h">
        <h2 id="next-h" ref={heading} tabIndex={-1}>{next.round}: {next.home ? "home against" : "away at"} {next.opponent.name}</h2>
        <p>{next.opponent.flavor}</p>
        <p className="num">Your team power <strong>{next.power.toFixed(1)}</strong>, theirs <strong>{next.opponent.power.toFixed(1)}</strong>.</p>
        {!next.started && squad}
        {!next.started && (
          <div className="row">
            <button type="button" className="btn" data-next disabled={busy || next.power === 0} onClick={() => void act(async () => { land.current = true; show(await api.seasonGame()); })}>Start game</button>
          </div>
        )}
        {next.started && trivia && !question && (
          <>
            <h3>Trivia boost: {earned} of {trivia.most} earned</h3>
            <p>Each correct answer adds 2.5% to your team power for this game.</p>
            {chosen.map((target, i) => (
              <label key={i} className="stack" style={{ gap: 4 }}>Boost {i + 1}
                <select value={target} onChange={(e) => setBoosts(chosen.map((x, k) => (k === i ? e.target.value : x)))}>
                  <option value="team">Whole squad</option>
                  {Object.entries(next.lineup).map(([slot, card]) => <option key={slot} value={slot}>{slot}: {card!.name}</option>)}
                </select>
              </label>
            ))}
            <div className="row">
              {trivia.asked < trivia.most && <button type="button" className="btn ghost" disabled={busy} onClick={ask}>Answer a question</button>}
              <button type="button" className="btn" data-next disabled={busy} onClick={() => void act(async () => setPlayed(await api.seasonPlay(s.number, next.game, chosen)))}>Kick off</button>
            </div>
          </>
        )}
      </section>
      {question && (
        <Trivia key={question.challenge_id} challenge={question}
          onOver={(right) => { setNote(right ? "Correct: boost earned." : "No boost this time."); void act(async () => show(await api.season())); }} />
      )}
      {next.started && !question && note && <p role="status">{note}</p>}
      <section aria-labelledby="match-h">
        <h2 id="match-h">Matchups</h2>
        <ul className="pairs">
          {["QB", "WR1", "WR2", "RB1", "RB2", "FLEX", "TE", "DEF"].map((slot) => {
            const a = next.lineup[slot], b = next.opponent.slots[slot];
            return <Pair key={slot} max={max} p={{ slot, name: a?.name ?? null, rating: a?.rating ?? 0, their_name: b?.name ?? null, their_rating: b?.rating ?? 0 }} />;
          })}
        </ul>
      </section>
      <details>
        <summary>League standings</summary>
        <p className="small">A simulated league. {s.playoff_wins_needed} wins reach the playoffs.</p>
        <TableWrap label="League standings"><table>
          <thead><tr><th scope="col" className="n">Rank</th><th scope="col">Team</th><th scope="col" className="n">Won</th><th scope="col" className="n">Lost</th></tr></thead>
          <tbody>{s.standings.map((x) => <tr key={x.name} className={x.you ? "mine" : undefined}><td className="n">{x.rank}</td><th scope="row">{x.name}</th><td className="n">{x.wins}</td><td className="n">{x.losses}</td></tr>)}</tbody>
        </table></TableWrap>
      </details>
      {s.games.length > 0 && (
        <details>
          <summary>Results so far</summary>
          <ul className="answers">{s.games.map((g) => <li key={g.game}><span>{g.round}: {g.home ? "vs" : "at"} {g.opponent}</span> <span className="end">{g.won ? "Won" : "Lost"} {g.score[0]}-{g.score[1]}</span></li>)}</ul>
        </details>
      )}
      {caps}
      <div className="row">
        {sure
          ? <><p>Abandon this season? Rewards already won stay.</p>
              <button type="button" className="btn" disabled={busy} onClick={() => void act(async () => { show(await api.seasonAbandon()); setSure(false); })}>Yes, abandon</button>
              <button type="button" className="btn ghost" onClick={() => setSure(false)}>Keep playing</button></>
          : <button type="button" className="btn ghost" onClick={() => setSure(true)}>Abandon season</button>}
      </div>
    </>
  );
}
