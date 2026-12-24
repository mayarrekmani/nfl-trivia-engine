"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import { confetti } from "@/components/arcade/Arcade";
import Pair from "@/components/match/Pair";
import Trivia from "@/components/match/Trivia";
import { api, ApiError, type Battle, type BattleView, type Challenge } from "@/lib/api";
import { cue } from "@/lib/sound";
import { useMeta } from "@/lib/useMeta";

const stars = (n: number) => "★".repeat(n) + "☆".repeat(3 - n);

export default function Battles() {
  const features = useMeta()?.features;
  const [view, setView] = useState<BattleView | null>(null);
  const [fight, setFight] = useState(false); // on the battle screen rather than the ladder
  const [question, setQuestion] = useState<Challenge | null>(null);
  const [boost, setBoost] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const working = useRef(false);
  const canvas = useRef<HTMLCanvasElement>(null);
  const land = useRef(false); // a battle was just started: focus follows the new screen
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { if (land.current && heading.current) { land.current = false; heading.current.focus(); } });

  const act = async (fn: () => Promise<void>) => {
    if (working.current) return;
    working.current = true; setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e as ApiError); }
    finally { working.current = false; setBusy(false); }
  };
  const show = (v: BattleView) => { setView(v); setQuestion(v.battle?.trivia.open ?? null); };
  const arrive = (v: BattleView) => { show(v); setFight(!!v.battle && !v.battle.done); };
  useEffect(() => { void api.battles().then(arrive, (e: ApiError) => setError(e)); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (features && !features.includes("battles")) return <><h1>Card battles</h1><p>Card battles are not switched on yet.</p></>;
  if (!view) return <div className="stack loading-page"><h1>Card battles</h1>{error ? <ErrorPanel error={error} onRetry={() => location.reload()} /> : <Skeleton lines={5} />}</div>;

  const b = fight ? view.battle : null;
  const start = (stage: number) => void act(async () => { land.current = true; show(await api.battleStart(stage)); setFight(true); setBoost(false); setNote(""); window.scrollTo(0, 0); });
  const autoFill = () => void act(async () => { await api.autoSquad(); show(await api.battles()); setNote("Your best cards are in."); });
  const caps = (
    <p className="small muted">
      Battle rewards left today: {view.caps.training.left} of {view.caps.training.cap} training points.
      Coins have no limit; training points above what is left are not paid later.
    </p>
  );

  if (!b) {
    return (
      <>
        <h1>Card battles: stage {view.next} of {view.stages}</h1>
        {error && <ErrorPanel error={error} />}
        <p>Eight position matchups decide each stage: win five. Trivia answers give boosts. Losing costs nothing.</p>
        {view.squad.empty > 0 && (
          <p><strong>Warning:</strong> {view.squad.empty} of 8 squad {view.squad.empty === 1 ? "slot is empty and loses its" : "slots are empty and lose their"} matchup. Open <Link href="/packs">Packs</Link> to fill them.</p>
        )}
        <div className="row">
          <button type="button" className="btn ghost" onClick={autoFill} disabled={busy}>Auto-fill my best squad</button>
          <Link href="/season">Edit squad</Link> <Link href="/collection">Collection</Link>
          <span className="num">Team power {view.squad.power.toFixed(1)}</span>
        </div>
        {note && <p role="status">{note}</p>}
        <div>
          <button type="button" className="btn" data-next disabled={busy || view.squad.power === 0} onClick={() => start(view.next)}>Fight stage {view.next}</button>
        </div>
        {caps}
        <ol className="ladder">
          {Array.from({ length: view.stages }, (_, i) => i + 1).map((n) => {
            const got = view.cleared[n] ?? 0, open = n <= view.next, boss = view.bosses[n];
            return (
              <li key={n}>
                <button type="button" className={`square${got ? " done" : ""}`} disabled={!open || busy || view.squad.power === 0} onClick={() => start(n)}>
                  <b><span className="sr-only">Stage </span>{n}</b>{" "}
                  {boss && <span>Boss<span className="sr-only">: {boss}</span></span>}{" "}
                  {got
                    ? <span><span aria-hidden="true">{stars(got)}</span><span className="sr-only">{got} of 3 stars</span></span>
                    : <span>{open ? "Open" : "Locked"}</span>}
                </button>
              </li>
            );
          })}
        </ol>
      </>
    );
  }

  const shown = b.matchups.length;
  const slot = b.slots[shown];
  const free = b.trivia.earned - b.spent;
  const canBoost = free > 0 && !!b.lineup[slot];
  const up = b.matchups.filter((m) => m.won).length;
  const reveal = () => void act(async () => {
    const v = await api.battleReveal(b.id, shown, boost && canBoost);
    const now = v.battle as Battle;
    show(v);
    setBoost(false);
    setNote("");
    cue(now.done ? (now.won ? "reveal" : "end") : "tick");
    if (now.done && now.won && canvas.current && (now.stars === 3 || now.boss)) confetti(canvas.current);
  });
  return (
    <>
      <h1 ref={heading} tabIndex={-1}>Stage {b.stage}: {b.opponent.name}</h1>
      <canvas ref={canvas} className="confetti" aria-hidden="true" />
      {error && <ErrorPanel error={error} />}
      <p>{b.boss && <strong>Boss battle. </strong>}{b.opponent.flavor}</p>
      <div className="ticker num" role="status">
        <span>You <b>{up}</b></span><span>{b.done ? "Final" : `${shown} of 8`}</span><span><b>{shown - up}</b> Them</span>
      </div>
      {b.done && b.rewards && (
        <div className="card stack">
          <p className={`result-banner${b.won ? " won" : ""}`}>{b.won ? (b.boss ? "Boss beaten!" : "Victory!") : "Defeat"}</p>
          {b.won && <p><span aria-hidden="true">{stars(b.stars ?? 0)} </span>{b.stars} of 3 stars.</p>}
          <p>
            {b.won
              ? `Earned: ${b.rewards.coins} coins, ${b.rewards.training} training points${b.rewards.packs.length ? ", and a pack waiting on the Packs page" : ""}.`
              : "Nothing lost. Upgrade your squad or earn more boosts and try again."}
          </p>
          {b.rewards.capped && <p className="small">Today&apos;s limit was reached: some of this reward was not paid.</p>}
          <div className="row">
            {b.won && b.stage < view.stages
              ? <button type="button" className="btn" data-next disabled={busy} onClick={() => start(b.stage + 1)}>Next stage</button>
              : <button type="button" className="btn" data-next disabled={busy} onClick={() => start(b.stage)}>Fight again</button>}
            <button type="button" className="btn ghost" onClick={() => { setFight(false); window.scrollTo(0, 0); }}>Back to the ladder</button>
          </div>
        </div>
      )}
      {!b.done && !question && (
        <div className="card stack">
          <p>Boosts: {free} ready, {b.spent} used. Each adds 8% to one card for its matchup.</p>
          {canBoost && (
            <label className="row"><input type="checkbox" checked={boost} onChange={(e) => setBoost(e.target.checked)} />Boost {b.lineup[slot]!.name} ({slot})</label>
          )}
          <div className="row">
            <button type="button" className="btn" data-next disabled={busy} onClick={reveal}>Reveal {slot}</button>
            {b.trivia.asked < b.trivia.most && (
              <button type="button" className="btn ghost" disabled={busy} onClick={() => void act(async () => setQuestion(await api.battleQuestion()))}>Answer a question for a boost</button>
            )}
            <button type="button" className="btn ghost" onClick={() => setFight(false)}>Back to the ladder</button>
          </div>
          {note && <p role="status">{note}</p>}
        </div>
      )}
      {question && (
        <Trivia key={question.challenge_id} challenge={question}
          onOver={(right) => { setNote(right ? "Correct: boost earned." : "No boost this time."); void act(async () => show(await api.battles())); }} />
      )}
      <ul className="pairs" aria-label="Matchups">
        {b.slots.map((s, i) => {
          const a = b.lineup[s], o = b.opponent.slots[s], m = b.matchups[i];
          return (
            <Pair key={s} max={99} winner={m ? (m.won ? "ours" : "theirs") : undefined}
              verdict={m ? `${m.won ? "You win" : "They win"}${m.boosted ? ", boosted" : ""}` : undefined}
              p={{ slot: s, name: a?.name ?? null, rating: a?.rating ?? 0, their_name: o?.name ?? null, their_rating: o?.rating ?? 0 }} />
          );
        })}
      </ul>
      {caps}
    </>
  );
}
