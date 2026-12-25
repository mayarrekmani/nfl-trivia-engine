"use client";
import { useEffect, useRef, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { seasonLine } from "@/components/match/line";
import Pair from "@/components/match/Pair";
import Reveal from "@/components/match/Reveal";
import DailyRound from "@/components/DailyRound";
import SquadBuilder from "@/components/squad/SquadBuilder";
import { api, ApiError, type Challenge, type Played, type SeasonView } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";

export default function SeasonPage() {
  const features = useMeta()?.features;
  const [view, setView] = useState<SeasonView | null>(null);
  const [question, setQuestion] = useState<Challenge | null>(null);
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
  const show = (v: SeasonView) => { setView(v); setQuestion(v.season?.next.clutch?.open ?? null); };
  const load = () => void act(async () => show(await api.season()));
  useEffect(() => { void api.season().then(show, (e: ApiError) => setError(e)); }, []);

  if (features && !features.includes("season")) {
    // the squad is edited here, so it stays when only season mode is off
    return features.includes("squad") ? <><h1>Squad</h1><SquadBuilder onChange={() => {}} /></> : <><h1>Season</h1><p>Season mode is not switched on yet.</p></>;
  }
  if (!view) return <div className="stack loading-page"><h1>Season</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</div>;
  if (played) {
    return <><h1>Season</h1><Reveal game={played} onNext={() => { show(played.overview); setPlayed(null); setNote(""); window.scrollTo(0, 0); }} /></>;
  }

  const s = view.season;
  const last = view.history.at(-1);
  // the builder saves on its own; the matchups and power below follow it
  const reread = () => void api.season().then(show, (e: ApiError) => setError(e));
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
        {view.recap && (
          <section className="card stack" aria-label="Season summary">
            <h2>Season {view.recap.number}: {view.recap.wins}-{view.recap.losses}</h2>
            <p>{view.recap.champion ? "Super Bowl champions! Your trophy is in the Hall of Fame." : "The season is over."}</p>
            {view.recap.standouts.length > 0 && <p>Standout cards: {view.recap.standouts.map((x) => `${x.name} (${x.margin > 0 ? "+" : ""}${x.margin})`).join(", ")}.</p>}
            <p className="num">Earned: {view.recap.rewards.coins} coins, {view.recap.rewards.xp} XP, {view.recap.rewards.training} training points.</p>
            <p><strong>Next goal:</strong> {view.recap.champion ? "win it again with a different squad." : "upgrade your weakest slot, shown below, then win one more game than last time."}</p>
          </section>
        )}
        <div className="card stack">
          <p>17 games against generated teams, then the playoffs with 9 wins. Close games have a clutch moment: one right answer tilts it your way.</p>
          <SquadBuilder onChange={reread} />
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
  const clutch = next.clutch;
  const max = 99;
  const finish = async () => setPlayed(await api.seasonPlay(s.number, next.game));
  // a close game stops at its clutch moment; any other is played straight through
  const simGame = () => void act(async () => {
    const v = await api.seasonGame();
    const started = v.season!.next;
    if (started.clutch?.moments.length) { land.current = true; show(v); } else setPlayed(await api.seasonPlay(s.number, started.game));
  });
  const simRest = () => void act(async () => {
    const r = await api.seasonSim(s.number, next.game);
    land.current = true;
    show(r.overview);
    setNote(`${r.played} ${r.played === 1 ? "game" : "games"} played${r.overview.season?.next.playoff ? ". You are in the playoffs" : ""}.`);
  });
  return (
    <>
      <h1>{seasonLine(s)}</h1>
      {error && <ErrorPanel error={error} />}
      <section className="card stack" aria-labelledby="next-h">
        <h2 id="next-h" ref={heading} tabIndex={-1}>{next.round}: {next.home ? "home against" : "away at"} {next.opponent.name}</h2>
        <p>{next.opponent.flavor}</p>
        <p className="num">Your team power <strong>{next.power.toFixed(1)}</strong>, theirs <strong>{next.opponent.power.toFixed(1)}</strong>.</p>
        {!next.started && (
          <div className="row">
            <button type="button" className="btn" data-next disabled={busy || next.power === 0} onClick={simGame}>Sim game</button>
            <button type="button" className="btn ghost" disabled={busy || next.power === 0} onClick={simRest}>Sim to end of season</button>
          </div>
        )}
        {next.started && !question && (
          <>
            {!!clutch?.moments.length && (
              <>
                <h3>Clutch {clutch.moments.length === 1 ? "moment" : "moments"}</h3>
                <ul>{clutch.moments.map((m) => <li key={m}>{m}.</li>)}</ul>
                <p>{clutch.earned ? "You delivered: the odds of this game moved your way." : clutch.asked ? "Missed. No penalty." : "Answer one question right to tilt the game your way. Skipping costs nothing."}</p>
              </>
            )}
            <div className="row">
              {!!clutch?.moments.length && !clutch.asked && <button type="button" className="btn" disabled={busy} onClick={() => void act(async () => setQuestion(await api.seasonQuestion()))}>Take the clutch question</button>}
              <button type="button" className={clutch?.asked ? "btn" : "btn ghost"} data-next disabled={busy} onClick={() => void act(finish)}>Finish the game</button>
            </div>
          </>
        )}
      </section>
      {question && <DailyRound key={question.challenge_id} challenge={question} onDone={reread} />}
      {note && <p role="status">{note}</p>}
      {!next.started && <SquadBuilder onChange={reread} />}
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
