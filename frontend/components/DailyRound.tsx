"use client";
import { useState } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import ChallengeCard from "@/components/ChallengeCard";
import Choices from "@/components/Choices";
import ClueList from "@/components/ClueList";
import ConnectionsRound from "@/components/ConnectionsRound";
import ErrorPanel from "@/components/ErrorPanel";
import PlayerCard from "@/components/PlayerCard";
import Reveal from "@/components/Reveal";
import { api, ApiError, type Challenge, type Reveal as RevealData } from "@/lib/api";

/** One step of the daily run (`lives` given), or a single question on its own. */
export default function DailyRound({ challenge, lives, onDone }: { challenge: Challenge; lives?: number; onDone: () => void }) {
  const run = lives !== undefined;
  const [c, setC] = useState(challenge);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState<{ reveal: RevealData; summary: string; won: boolean; passed?: boolean } | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  const act = async (fn: () => Promise<void>) => {
    if (busy) return;
    setBusy(true); setError(null);
    try { await fn(); } catch (e) {
      if (e instanceof ApiError && e.status === 409 && e.detail === "round already over") onDone();
      else setError(e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry."));
    } finally { setBusy(false); }
  };
  const submit = (a: Answer) => void act(async () => {
    const r = await api.validate(c.challenge_id, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    if (r.round_over) {
      const won = r.result === "correct";
      return setOver({ reveal: r.reveal ?? await api.reveal(c.challenge_id), summary: !run ? (won ? "Correct." : "Round over, not this time.") : won ? `Correct. +${r.points}.` : "Not this time. You lost a life.", won });
    }
    setC({ ...c, attempts_left: r.attempts_left });
    setNote(r.result === "unknown_player" ? "No player by that name. Nothing counted." : `${r.player?.name ?? a.label}: not this one.`);
  });
  const clue = () => void act(async () => setC({ ...c, clues: (await api.clue(c.challenge_id)).clues }));
  const giveUp = () => void act(async () => setOver({ reveal: await api.reveal(c.challenge_id), summary: run ? "Passed. You lost a life." : "Here is the answer.", won: false, passed: true }));

  if (over) return <Reveal outcome={over.won ? "right" : over.passed ? "gaveup" : "wrong"} challengeId={c.challenge_id} reveal={over.reveal} summary={over.summary} headshotUrl={c.headshot_url} level={false} onNext={onDone} nextLabel={!run ? "Next" : !over.won && lives === 1 ? "See the leaderboard" : "Next question"} />;

  return (
    <div className="stack">
      <ChallengeCard challenge={c} />
      <div className={c.mode === "player_identification" ? "daily-who stack" : "stack"}>
        {c.mode === "player_identification" && <PlayerCard headshotUrl={c.headshot_url} attemptsLeft={run ? undefined : c.attempts_left} />}
        <div className="stack">
          {c.clues && <ClueList clues={c.clues} />}
          {error && <ErrorPanel error={error} />}
          {c.mode === "connections"
            ? <ConnectionsRound challenge={c} busy={busy} onPick={(o) => submit({ answer: o, label: o })} />
            : c.choices?.length ? <Choices names={c.choices} busy={busy} onPick={submit} /> : <AnswerInput onSubmit={submit} busy={busy} />}
          <p role="status" className={note ? "bad" : "muted"}>{note || (!run && c.attempts_left != null ? `${c.attempts_left} guesses left` : "")}</p>
          <div className="row">
            {c.mode === "career_detective" && <button type="button" className="btn" onClick={clue} aria-disabled={busy || c.clues?.at(-1)?.kind === "photo"}>Next clue</button>}
            <button type="button" className="btn ghost" onClick={giveUp} disabled={busy}>{run ? "Pass (costs a life)" : "Give up"}</button>
          </div>
        </div>
      </div>
    </div>
  );
}
