"use client";
import { useEffect, useRef, useState } from "react";
import { confetti } from "@/components/arcade/Arcade";
import UltimateCard from "@/components/card/UltimateCard";
import { api, type Battle, type BattleCard, type Round, type Stat, type UCard } from "@/lib/api";
import { cue } from "@/lib/sound";

export const STATS: Record<Stat, [string, string]> = { str: ["STR", "Strength"], spd: ["SPD", "Speed"], skl: ["SKL", "Skill"], def: ["DEF", "Defense"], clt: ["CLT", "Clutch"] };
export const stars = (n: number) => "★".repeat(n) + "☆".repeat(3 - n);
const last = (name: string) => name.split(" ").slice(1).join(" ") || name;

// the full card (history, stats table) comes from the public catalogue, one request per card
const fetching = new Map<string, Promise<UCard>>(); // shared, so a card shown twice is asked for once
function Card({ c }: { c: BattleCard }) {
  const [full, setFull] = useState<UCard | null>(null);
  useEffect(() => {
    let live = true;
    const ask = fetching.get(c.card_id) ?? api.ultimateCard(c.card_id);
    fetching.set(c.card_id, ask);
    ask.then((u) => { if (live) setFull(u); }, () => { fetching.delete(c.card_id); /* the plain face stays */ });
    return () => { live = false; };
  }, [c.card_id]);
  if (full) return <UltimateCard card={full} />;
  return <div className="plain-card"><b>{c.name}</b><span>{c.position} {c.rating}</span></div>;
}

/** Why the round went the way it did, in words. */
function why(r: Round): string {
  const [, long] = STATS[r.stat], by = Math.abs(r.mine_value - r.theirs_value);
  if (r.winner === "draw") return `${long} was called and both had ${r.mine_value}.`;
  if (!by) return `${long} was called and both had ${r.mine_value}: the higher overall rating takes it, ${r.winner === "you" ? "yours" : "theirs"}.`;
  return `${long} decided it: ${r.mine_value} against ${r.theirs_value}, ${r.winner === "you" ? "yours" : "theirs"} by ${by}.`;
}

function Bar({ side, who, value }: { side: "mine" | "theirs"; who: string; value: number | null }) {
  return (
    <p className={`meter ${side}`}>
      <span>{who}</span> <b className="num">{value ?? "?"}</b>
      <i aria-hidden="true"><i style={{ width: value == null ? 0 : `${Math.min(100, (value / 104) * 100)}%` }} /></i>
    </p>
  );
}

/** Every round in one line each, and the card that won by the most. */
function Recap({ b }: { b: Battle }) {
  if (!b.rounds.length) return null;
  const name = (id: string) => b.hand.find((c) => c.card_id === id)?.name ?? "Your card";
  const best = b.rounds.filter((r) => r.winner === "you").sort((a, z) => (z.mine_value - z.theirs_value) - (a.mine_value - a.theirs_value))[0];
  return (
    <div className="recap">
      <ol aria-label="How it went">
        {b.rounds.map((r, i) => (
          <li key={i}>{STATS[r.stat][0]}: {name(r.mine)} {r.mine_value}, {r.theirs.name} {r.theirs_value}. <b>{r.winner === "you" ? "Yours" : r.winner === "them" ? "Theirs" : "Level"}</b></li>
        ))}
      </ol>
      {best && <p>Star of the match: <b>{name(best.mine)}</b>, {STATS[best.stat][1]} by {best.mine_value - best.theirs_value}.</p>}
    </div>
  );
}

interface Props {
  battle: Battle; stages: number; busy: boolean;
  onLock: (card: string, stat: Stat) => Promise<Battle | null>; onForfeit: () => void; onAgain: (stage: number | null) => void; onBack: () => void;
}

export default function Arena({ battle: b, stages, busy, onLock, onForfeit, onAgain, onBack }: Props) {
  const [choice, setChoice] = useState<string | null>(null);
  const [called, setCalled] = useState<Stat | null>(null);
  const [shown, setShown] = useState<number | null>(null); // the round being revealed, until "Next round"
  const [sure, setSure] = useState(false);
  const canvas = useRef<HTMLCanvasElement>(null);
  const top = useRef<HTMLHeadingElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const timer = useRef<number>(undefined);
  const finale = useRef<HTMLElement>(null);
  useEffect(() => { top.current?.focus({ preventScroll: true }); window.scrollTo(0, 0); return () => window.clearTimeout(timer.current); }, [b.id]);

  const over = b.done && shown === null;
  useEffect(() => {
    if (!over) return;
    finale.current?.focus(); // "See the result" is gone: focus, and a screen reader, move here
    if (b.rewards) window.dispatchEvent(new CustomEvent("gifts", { detail: b.rewards })); // level rewards to claim
    if (b.result === "won" && canvas.current) confetti(canvas.current);
  }, [over, b.result, b.rewards]);

  const used = new Set(b.rounds.map((r) => r.mine));
  const left = b.hand.filter((c) => !used.has(c.card_id));
  const round = shown === null ? null : b.rounds[shown];
  const offered = b.stats ?? (b.stat ? [b.stat] : []); // a server from before the choice sends one
  const stat = round?.stat ?? (called && offered.includes(called) ? called : b.stat);
  const mine = b.hand.find((c) => c.card_id === (round?.mine ?? choice)) ?? null;
  // the score only moves when a round has been seen
  const counted = shown === null ? b.rounds : b.rounds.slice(0, shown + 1);
  const up = counted.filter((r) => r.winner === "you").length, down = counted.filter((r) => r.winner === "them").length;

  const lock = async () => {
    if (!choice || !stat) return;
    cue("reveal");
    const now = await onLock(choice, stat);
    if (!now) return;
    const n = now.rounds.length - 1;
    setShown(n);
    setChoice(null);
    setCalled(null);
    stage.current?.scrollIntoView({ block: "start" });
    const sound = now.rounds[n].winner === "them" ? "wrong" : "correct";
    timer.current = window.setTimeout(() => cue(sound), window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 1500);
  };
  const next = () => {
    window.clearTimeout(timer.current);
    setShown(null);
    if (b.done) { cue(b.result === "won" ? "levelup" : "end"); window.scrollTo(0, 0); }
  };

  const title = b.kind === "campaign" ? `Stage ${b.stage}: ${b.name}` : `You against ${b.name}`;
  return (
    <div className="arena stack">
      <canvas ref={canvas} className="confetti" aria-hidden="true" />
      <h1 ref={top} tabIndex={-1}>{title}</h1>
      {b.boss && <p><strong>Boss battle.</strong></p>}
      <div className="scoreline num" role="status">
        <span className="mine">You <b>{up}</b></span>
        <ol aria-label="Rounds">
          {Array.from({ length: b.of }, (_, i) => {
            const r = counted[i];
            return <li key={i} className={r?.winner ?? (i === counted.length && !b.done ? "now" : "")}>
              <span className="sr-only">Round {i + 1}: {r ? (r.winner === "you" ? "yours" : r.winner === "them" ? "theirs" : "level") : "to play"}</span>
            </li>;
          })}
        </ol>
        <span className="theirs"><b>{down}</b> Them</span>
      </div>

      {over ? (
        <section ref={finale} tabIndex={-1} className={`finale ${b.result}`} aria-label="Result">
          <p className="finale-word">{b.result === "won" ? (b.boss ? "Boss beaten!" : "Victory!") : b.result === "lost" ? "Defeat" : "Draw"}</p>
          {b.forfeit && <p>You gave up, or the battle was left too long.</p>}
          {b.kind === "campaign" && b.result === "won" && <p><span aria-hidden="true">{stars(b.stars ?? 0)} </span>{b.stars} of 3 stars.</p>}
          {b.trophies != null && <p>{b.trophies > 0 ? `+${b.trophies} ${b.trophies === 1 ? "trophy" : "trophies"}` : "No trophies this time."}</p>}
          {b.rewards && <p>
            {b.rewards.coins || b.rewards.xp || b.rewards.training
              ? `Earned: ${[[b.rewards.coins, "coins"], [b.rewards.xp, "XP"], [b.rewards.training, "training points"]].filter(([n]) => n).map((x) => x.join(" ")).join(", ")}${b.rewards.packs.length ? ", and a pack waiting on the Packs page" : ""}.`
              : b.result === "won" ? "Nothing more to earn here today." : "Nothing lost."}
          </p>}
          {b.rewards?.capped && <p className="small">Today&apos;s limit was reached: some of this reward was not paid.</p>}
          <Recap b={b} />
          <div className="row">
            {b.kind === "campaign"
              ? b.result === "won" && b.stage! < stages
                ? <button type="button" className="btn" data-next disabled={busy} onClick={() => onAgain(b.stage! + 1)}>Next stage</button>
                : <button type="button" className="btn" data-next disabled={busy} onClick={() => onAgain(b.stage)}>Fight again</button>
              : <button type="button" className="btn" data-next disabled={busy} onClick={() => onAgain(null)}>Find another opponent</button>}
            <button type="button" className="btn ghost" onClick={onBack}>Back to battles</button>
          </div>
        </section>
      ) : stat && (
        <>
          <div ref={stage} className={`showdown${round ? ` reveal ${round.winner}` : ""}`} key={b.rounds.length - (round ? 1 : 0)}>
            <div className="spot">
              <h2><span>{STATS[stat][1]}</span></h2>
              <p>Round {(shown ?? b.rounds.length) + 1} of {b.of}. The higher {STATS[stat][0]} takes it.</p>
              {!round && offered.length > 1 && (
                <div className="row call" role="group" aria-label="Call a stat">
                  <span>Your call:</span>
                  {offered.map((s) => (
                    <button key={s} type="button" className="btn ghost" aria-pressed={s === stat} onClick={() => { setCalled(s); cue("tick"); }}>
                      {s === stat && <span aria-hidden="true">✓ </span>}{STATS[s][1]}
                    </button>
                  ))}
                </div>
              )}
            </div>
            <div className="duel">
              <div className="seat mine" role="group" aria-label="Your card">
                {mine ? <Card key={mine.card_id} c={mine} /> : <div className="slot-empty">Choose a card below</div>}
              </div>
              <span className="versus" aria-hidden="true">VS</span>
              <div className="seat theirs" role="group" aria-label={`${b.name}'s card`}>
                {round ? <Card key={round.theirs.card_id} c={round.theirs} /> : <div className="face-down"><b aria-hidden="true">?</b><span className="sr-only">Hidden until you lock in</span></div>}
              </div>
            </div>
            <div className="meters">
              <Bar side="mine" who="You" value={mine ? mine.values[stat] : null} />
              <Bar side="theirs" who="Them" value={round ? round.theirs_value : null} />
            </div>
            <p className="verdict" role="status">
              {round && (round.winner === "you" ? "You take the round" : round.winner === "them" ? "They take the round" : "Dead level: nobody takes it")}
            </p>
            {round && <p className="why small">{why(round)}</p>}
          </div>
          <div className="row actions">
            {round
              ? <button type="button" className="btn" data-next onClick={next}>{b.done ? "See the result" : "Next round"}</button>
              : <button type="button" className="btn" data-next disabled={busy || !choice} onClick={() => void lock()}>{mine ? `Lock in ${last(mine.name)}` : "Lock in"}</button>}
          </div>
          {!round && (
            <ul className="hand" aria-label="Your hand">
              {left.map((c) => (
                <li key={c.card_id}>
                  <Card c={c} />
                  <button type="button" className="pick" aria-pressed={choice === c.card_id} onClick={() => { setChoice(c.card_id); cue("tick"); }}>
                    <span>{choice === c.card_id && <span aria-hidden="true">✓ </span>}{last(c.name)}</span> <b className="num">{STATS[stat][0]} {c.values[stat]}</b>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
      {!b.done && (
        <div className="row">
          <button type="button" className="btn ghost" onClick={onBack}>Leave for now</button>
          {sure
            ? <><button type="button" className="btn ghost" disabled={busy} onClick={onForfeit}>Yes, give up</button><button type="button" className="btn ghost" onClick={() => setSure(false)}>Keep playing</button></>
            : <button type="button" className="btn ghost" onClick={() => setSure(true)}>Give up</button>}
        </div>
      )}
      <p className="small muted">Level numbers go to the higher overall rating; level on both is nobody&apos;s. Position bonus: +5 on STR for runners, tight ends and linemen, SPD for receivers and backs, DEF for defenders, SKL and CLT for quarterbacks.</p>
    </div>
  );
}
