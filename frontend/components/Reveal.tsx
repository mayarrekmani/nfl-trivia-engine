"use client";
import { useEffect, useRef } from "react";
import type { Reveal as RevealData } from "@/lib/api";
import DifficultyPicker from "./DifficultyPicker";
import ErrorPanel from "./ErrorPanel";
import Icon, { type IconName } from "./Icon";
import RewardSlot from "./arcade/RewardSlot";
import PlayerCard, { PlayerFacts } from "./PlayerCard";
import ReportQuestion from "./ReportQuestion";
import Skeleton from "./Skeleton";
import TableWrap from "./TableWrap";

export type Outcome = "right" | "wrong" | "timeout" | "gaveup";
const VERDICTS: Record<Outcome, [IconName, string]> = { right: ["check", "Correct!"], wrong: ["x", "Not this time"], timeout: ["clock", "Time's up"], gaveup: ["flag", "You gave up"] };

/** Round-end reveal. `reveal` null means still loading. Focus moves to the heading when it appears. */
export default function Reveal({ reveal, challengeId, summary, headshotUrl, onNext, onAgain, nextBusy, nextLabel = "Next round", level = true, outcome }: {
  reveal: RevealData | null; challengeId?: string; summary: string; headshotUrl?: string | null; onNext: () => void; onAgain?: () => void; nextBusy?: boolean; nextLabel?: string; level?: boolean; outcome?: Outcome;
}) {
  const h = useRef<HTMLHeadingElement>(null);
  useEffect(() => { h.current?.focus(); }, []);
  const ranked = reveal?.eligible?.some((a) => a.value !== 0); // a grid square has nothing to rank by
  return (
    <section className="card over stack" aria-labelledby="reveal-h" aria-busy={!reveal}>
      <h2 id="reveal-h" ref={h} tabIndex={-1}>Round over</h2>
      {outcome && <p className={`verdict ${outcome}`}><Icon name={VERDICTS[outcome][0]} /> {VERDICTS[outcome][1]}</p>}
      <p>{summary}</p>
      {reveal?.connection && <p>The connection: <strong>{reveal.connection}</strong></p>}
      <div className="row">
        <button type="button" className="btn" data-next onClick={onNext} disabled={nextBusy}>{nextLabel}</button>
        {onAgain && <button type="button" className="btn ghost" onClick={onAgain}>Play again</button>}
      </div>
      <RewardSlot id={challengeId} />
      {level && <DifficultyPicker />}
      {!reveal && <Skeleton lines={4} />}
      {reveal?.player && (
        <div className="reveal-grid two">
          <PlayerCard headshotUrl={reveal.player.headshot_url ?? headshotUrl ?? null} over />
          <PlayerFacts player={reveal.player} />
        </div>
      )}
      {reveal && !reveal.player && !reveal.eligible && !reveal.connection && <ErrorPanel error="No reveal data came back for this round." />}
      {reveal?.accepted && reveal.accepted.length > 0 && (
        <TableWrap label="Your answers"><table>
          <caption>Your answers</caption>
          <thead><tr><th scope="col">Player</th><th scope="col" className="n">Value</th><th scope="col" className="n">Points</th></tr></thead>
          <tbody>{reveal.accepted.map((a) => <tr key={a.player_id}><th scope="row">{a.name}</th><td className="n">{a.value.toLocaleString()}</td><td className="n">+{a.points}</td></tr>)}</tbody>
        </table></TableWrap>
      )}
      {reveal?.eligible && (
        <TableWrap label="Best answers"><table>
          <caption>{ranked ? "Best" : "Some"} answers, {ranked ? "top" : "showing"} {reveal.eligible.length} of {reveal.eligible_count ?? reveal.eligible.length}</caption>
          <thead><tr><th scope="col">Player</th>{ranked && <th scope="col" className="n">Value</th>}</tr></thead>
          <tbody>{reveal.eligible.map((a) => <tr key={a.player_id}><th scope="row">{a.name}</th>{ranked && <td className="n">{a.value.toLocaleString()}</td>}</tr>)}</tbody>
        </table></TableWrap>
      )}
      {reveal && challengeId && <ReportQuestion key={challengeId} challengeId={challengeId} />}
    </section>
  );
}
