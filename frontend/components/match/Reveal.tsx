"use client";
import { useEffect, useRef, useState } from "react";
import { confetti } from "@/components/arcade/Arcade";
import type { Played } from "@/lib/api";
import { cue } from "@/lib/sound";
import Pair from "./Pair";

const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export function banner(g: Played): string {
  if (g.champion && g.result.won && g.season_over) return "Super Bowl champions!";
  if (!g.result.won) return "Defeat";
  return g.result.chance < 0.4 ? "Upset!" : "Victory!";
}

/** The show: cards face off, the score ticks through the plays, then the banner and the rewards. */
export default function Reveal({ game: g, onNext }: { game: Played; onNext: () => void }) {
  const r = g.result;
  const [shown, setShown] = useState(() => (calm() ? r.recap.length : 0));
  const done = shown >= r.recap.length;
  const canvas = useRef<HTMLCanvasElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { cue("reveal"); heading.current?.focus(); }, []);
  useEffect(() => {
    if (done) return;
    const t = setTimeout(() => { setShown(shown + 1); cue("tick"); }, shown ? 700 : 1500);
    return () => clearTimeout(t);
  }, [shown, done]);
  useEffect(() => {
    if (!done) return;
    window.dispatchEvent(new CustomEvent("gifts", { detail: r.rewards }));
    cue(r.won ? "reveal" : "end");
    if (r.won && canvas.current && (g.champion || r.score[0] - r.score[1] >= 14 || r.chance < 0.4)) confetti(canvas.current);
  }, [done, r, g.champion]);

  const score = shown ? r.recap[shown - 1].score : [0, 0];
  const max = Math.max(1, ...r.breakdown.map((b) => Math.max(b.ours, b.theirs)));
  return (
    <section className="stack" aria-labelledby="game-h">
      <canvas ref={canvas} className="confetti" aria-hidden="true" />
      <h2 id="game-h" ref={heading} tabIndex={-1}>{g.round}: your squad vs {g.opponent.name}</h2>
      <div className="ticker num" role="status" aria-label={done ? "Final score" : "Score"}>
        <span>You <b>{score[0]}</b></span><span>{done ? "Final" : "Live"}</span><span><b>{score[1]}</b> {g.opponent.name}</span>
      </div>
      {done && <p className={`result-banner${r.won ? " won" : ""}`}>{banner(g)}</p>}
      {!done && <div><button type="button" className="btn ghost" data-next onClick={() => setShown(r.recap.length)}>Skip</button></div>}
      {done && (
        <div className="card stack">
          <p>
            Team power {r.power.toFixed(1)} against {r.their_power.toFixed(1)}. That gave you a {Math.round(100 * r.chance)}% chance to win.
          </p>
          {!!r.clutch?.moments.length && (
            <p>Clutch: {r.clutch.moments.join("; ")}. {r.clutch.bonus ? `Your answer added ${Math.round(100 * r.clutch.bonus)} points to your chance.` : "No bonus this time."}</p>
          )}
          <p>
            Earned: {r.rewards.coins} coins, {r.rewards.xp} XP, {r.rewards.training} training points
            {r.rewards.packs.length > 0 && ", and a pack waiting on the Packs page"}.
          </p>
          {r.rewards.capped && <p className="small">Today&apos;s limit was reached: some of this reward was not paid.</p>}
          <div className="row">
            <button type="button" className="btn" data-next onClick={onNext}>{g.season_over ? "Season summary" : "Next game"}</button>
          </div>
        </div>
      )}
      <h3>Matchups</h3>
      <ul className="pairs">
        {r.breakdown.map((b, i) => {
          const edge = b.ours - b.theirs;
          return (
            <Pair key={b.slot} p={b} powers max={max} delay={i * 150}
              verdict={Math.abs(edge) < 0.05 ? "Even" : `${edge > 0 ? "You" : "Them"} +${Math.abs(edge).toFixed(1)}`}
              winner={Math.abs(edge) < 0.05 ? undefined : edge > 0 ? "ours" : "theirs"} />
          );
        })}
      </ul>
      <h3>Play by play</h3>
      <ol className="answers">
        {r.recap.slice(0, shown).map((p, i) => (
          <li key={i}><span className="small">Q{p.quarter}</span> <span>{p.ours ? "You" : g.opponent.name}: {p.text}.</span> <span className="end">{p.score[0]}-{p.score[1]}</span></li>
        ))}
      </ol>
    </section>
  );
}
