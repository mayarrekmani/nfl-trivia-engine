"use client";
import { useState } from "react";
import AnswerInput from "@/components/AnswerInput";
import AnswerList, { announce } from "@/components/AnswerList";
import ChallengeCard from "@/components/ChallengeCard";
import ClueList from "@/components/ClueList";
import ErrorPanel from "@/components/ErrorPanel";
import Reveal from "@/components/Reveal";
import Scorebug from "@/components/Scorebug";
import StatusMessage from "@/components/StatusMessage";
import { useLevel } from "@/lib/useLevel";
import { api, ApiError, type Clue, type Difficulty } from "@/lib/api";
import { useGame } from "@/lib/useGame";
import { LEVEL_HINT } from "@/components/DifficultyPicker";

const LAST = "photo";

export default function Detective() {
  const g = useGame("career_detective");
  const [difficulty, setDifficulty, ready] = useLevel<Difficulty>("medium");
  const [more, setMore] = useState<{ id: string; clues: Clue[] } | null>(null);
  const [asking, setAsking] = useState(false);
  const [clueError, setClueError] = useState<ApiError | null>(null);
  const c = g.challenge;
  const playing = g.phase === "playing" && c;
  const ended = g.phase === "ended" && c;
  const clues = (more && more.id === c?.challenge_id ? more.clues : c?.clues) ?? [];
  const flash = g.last && g.last.result !== "correct" ? g.tries.length : 0;

  const ask = async () => {
    if (!c || asking || g.busy || clues.at(-1)?.kind === LAST) return;
    setAsking(true); setClueError(null);
    try { const r = await api.clue(c.challenge_id); setMore({ id: c.challenge_id, clues: r.clues }); }
    catch (e) { setClueError(e as ApiError); }
    finally { setAsking(false); }
  };

  return (
    <>
      <h1>Career Detective</h1>
      <div className="sr-only"><StatusMessage>{playing ? `New round. ${c.prompt} ${c.rules_text}` : ""}</StatusMessage></div>
      {g.error && <ErrorPanel error={g.error} onRetry={g.error.status === 409 ? undefined : g.retry} />}
      {g.phase === "idle" && (
        <div className="play">
          <form className="card a-challenge" onSubmit={(e) => { e.preventDefault(); g.generate({ difficulty }); }}>
            <p>One hidden player. Ask for clues one at a time, and guess whenever you like.</p>
            <label className="stack" style={{ gap: 8 }}>Difficulty
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value as Difficulty)}>
                {["easy", "medium", "hard", "expert", "random"].map((d) => <option key={d} value={d}>{d[0].toUpperCase() + d.slice(1)}</option>)}
              </select>
              <span className="small">{LEVEL_HINT[difficulty]}</span>
            </label>
            <button type="submit" className="btn" disabled={g.busy || !ready}>Start round</button>
          </form>
          <div className="a-side"><div className="a-score"><Scorebug stats={g.stats} difficulty={difficulty} /></div></div>
        </div>
      )}
      {g.phase === "loading" && !g.error && <ChallengeCard challenge={null} />}
      {(playing || ended) && (
        <div className="play">
          <div className="a-challenge"><ChallengeCard key={c.challenge_id} challenge={c} over={!!ended} /></div>
          {playing && (
            <div className="a-input stack">
              <AnswerInput onSubmit={g.submit} busy={g.busy} flash={flash} />
              <StatusMessage tone={g.last?.result === "correct" ? "ok" : g.last ? "bad" : undefined}>{g.last && announce(g.last, g.tries[0]?.label ?? "", c)}</StatusMessage>
              {c.attempts_left != null && <p className="muted small">{c.attempts_left} guesses left</p>}
              {clueError && <ErrorPanel error={clueError} onRetry={ask} />}
              {clues.at(-1)?.kind === LAST && <p className="muted small" id="no-clues">That was the last clue.</p>}
              <div className="row">
                {/* aria-disabled keeps keyboard focus on the button between clues */}
                <button type="button" className="btn" onClick={ask} aria-describedby={clues.at(-1)?.kind === LAST ? "no-clues" : undefined} aria-disabled={asking || g.busy || clues.at(-1)?.kind === LAST}>Next clue</button>
                <button type="button" className="btn ghost" onClick={g.giveUp} disabled={g.busy}>Give up</button>
              </div>
            </div>
          )}
          {ended && (
            <div className="a-input">
              <Reveal outcome={g.outcome} challengeId={c.challenge_id} reveal={g.reveal} nextBusy={g.busy} onNext={g.next} onAgain={g.reset}
                summary={g.named > 0 ? "You named the player." : "Here is who it was."} />
            </div>
          )}
          {playing && <div className="a-answers"><AnswerList tries={g.tries} challenge={c} /></div>}
          <div className="a-side">
            {playing && <div className="a-player"><ClueList clues={clues} /></div>}
            <div className="a-score"><Scorebug stats={g.stats} difficulty={c.difficulty} last={g.last} active /></div>
          </div>
        </div>
      )}
    </>
  );
}
