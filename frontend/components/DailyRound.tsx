"use client";
import { useState } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import ChallengeCard from "@/components/ChallengeCard";
import Choices from "@/components/Choices";
import ClueList from "@/components/ClueList";
import ErrorPanel from "@/components/ErrorPanel";
import PlayerCard from "@/components/PlayerCard";
import Reveal from "@/components/Reveal";
import { api, ApiError, type Challenge, type Reveal as RevealData } from "@/lib/api";

/** One round of the daily. It reuses the normal answer, clue and give-up calls. */
export default function DailyRound({ challenge, onDone }: { challenge: Challenge; onDone: () => void }) {
  const [c, setC] = useState(challenge);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState<{ reveal: RevealData; summary: string } | null>(null);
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
    if (r.round_over) return setOver({ reveal: r.reveal ?? await api.reveal(c.challenge_id), summary: r.result === "correct" ? "Correct." : "Round over, not this time." });
    setC({ ...c, attempts_left: r.attempts_left });
    setNote(r.result === "unknown_player" ? "No player by that name. Nothing counted." : `${r.player?.name ?? a.label}: not this one.`);
  });
  const clue = () => void act(async () => setC({ ...c, clues: (await api.clue(c.challenge_id)).clues }));
  const giveUp = () => void act(async () => setOver({ reveal: await api.reveal(c.challenge_id), summary: "Here is the answer." }));

  if (over) return <Reveal challengeId={c.challenge_id} reveal={over.reveal} summary={over.summary} headshotUrl={c.headshot_url} onNext={onDone} nextLabel="Next" />;

  return (
    <div className="stack">
      <ChallengeCard challenge={c} />
      <div className={c.mode === "player_identification" ? "daily-who stack" : "stack"}>
        {c.mode === "player_identification" && <PlayerCard headshotUrl={c.headshot_url} attemptsLeft={c.attempts_left} />}
        <div className="stack">
          {c.clues && <ClueList clues={c.clues} />}
          {error && <ErrorPanel error={error} />}
          {c.choices?.length ? <Choices names={c.choices} busy={busy} onPick={submit} /> : <AnswerInput onSubmit={submit} busy={busy} />}
          <p role="status" className={note ? "bad" : "muted"}>{note || (c.attempts_left != null ? `${c.attempts_left} guesses left` : "")}</p>
          <div className="row">
            {c.clues && <button type="button" className="btn" onClick={clue} aria-disabled={busy || c.clues.at(-1)?.kind === "photo"}>Next clue</button>}
            <button type="button" className="btn ghost" onClick={giveUp} disabled={busy}>Give up</button>
          </div>
        </div>
      </div>
    </div>
  );
}
