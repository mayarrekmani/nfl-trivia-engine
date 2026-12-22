"use client";
import AnswerInput from "@/components/AnswerInput";
import AnswerList, { announce } from "@/components/AnswerList";
import ChallengeCard from "@/components/ChallengeCard";
import ErrorPanel from "@/components/ErrorPanel";
import Reveal from "@/components/Reveal";
import Scorebug from "@/components/Scorebug";
import StatusMessage from "@/components/StatusMessage";
import { type Difficulty } from "@/lib/api";
import { useLevel } from "@/lib/useLevel";
import { useGame } from "@/lib/useGame";

export default function Milestones() {
  const g = useGame("milestone");
  const [difficulty, setDifficulty] = useLevel<Difficulty>("medium");
  const c = g.challenge;
  const playing = g.phase === "playing" && c;
  const ended = g.phase === "ended" && c;
  const flash = g.last && g.last.result !== "correct" ? g.tries.length : 0;

  return (
    <>
      <h1>Milestones</h1>
      <div className="sr-only"><StatusMessage>{playing ? `New round. ${c.prompt} ${c.rules_text}` : ""}</StatusMessage></div>
      {g.error && <ErrorPanel error={g.error} onRetry={g.error.status === 409 ? undefined : g.retry} />}
      {g.phase === "idle" && (
        <form className="card stack" onSubmit={(e) => { e.preventDefault(); g.generate({ difficulty }); }}>
          <p>Name a player who reached the mark in any one season. Three attempts.</p>
          <label className="stack" style={{ gap: 8 }}>Difficulty
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value as Difficulty)}>
              {["easy", "medium", "hard", "expert"].map((d) => <option key={d} value={d}>{d[0].toUpperCase() + d.slice(1)}</option>)}
            </select>
          </label>
          <div><button type="submit" className="btn" disabled={g.busy}>Start round</button></div>
        </form>
      )}
      {g.phase === "loading" && !g.error && <ChallengeCard challenge={null} />}
      {(playing || ended) && (
        <div className="play">
          <div className="a-challenge"><ChallengeCard challenge={c} over={!!ended} /></div>
          {playing && (
            <div className="a-input stack">
              <AnswerInput onSubmit={g.submit} busy={g.busy} flash={flash} />
              <StatusMessage tone={g.last?.result === "correct" ? "ok" : g.last ? "bad" : undefined}>{g.last && announce(g.last, g.tries[0]?.label ?? "", c)}</StatusMessage>
              <div><button type="button" className="btn ghost" onClick={g.giveUp} disabled={g.busy}>Give up</button></div>
            </div>
          )}
          {ended && (
            <div className="a-input">
              <Reveal challengeId={c.challenge_id} reveal={g.reveal} nextBusy={g.busy} onNext={g.next} onAgain={g.reset}
                summary={g.named > 0 ? "You named one." : "Here are some who did it."} />
            </div>
          )}
          {playing && <div className="a-answers"><AnswerList tries={g.tries} challenge={c} /></div>}
          <div className="a-side"><div className="a-score"><Scorebug stats={g.stats} difficulty={c.difficulty} last={g.last} active /></div></div>
        </div>
      )}
    </>
  );
}
