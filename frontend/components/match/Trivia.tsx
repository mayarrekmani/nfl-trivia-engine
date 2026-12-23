"use client";
import { useState } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import Choices from "@/components/Choices";
import PlayerCard from "@/components/PlayerCard";
import { api, ApiError, type Challenge } from "@/lib/api";

/** One photo question for a boost. The server checks it like any round; `onOver` says when it ends. */
export default function Trivia({ challenge: c, onOver }: { challenge: Challenge; onOver: (right: boolean) => void }) {
  const [left, setLeft] = useState(c.attempts_left);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    try { await fn(); } catch (e) { setNote((e as ApiError).message); } finally { setBusy(false); }
  };
  const submit = (a: Answer) => void run(async () => {
    const r = await api.validate(c.challenge_id, { answer: a.answer, player_id: a.player_id });
    if (r.round_over) return onOver(r.result === "correct");
    setLeft(r.attempts_left);
    setNote(r.message);
  });
  const giveUp = () => void run(async () => { await api.reveal(c.challenge_id); onOver(false); });
  return (
    <section className="card stack" aria-label="Trivia boost question">
      <h2>{c.prompt}</h2>
      <PlayerCard headshotUrl={c.headshot_url} attemptsLeft={left} />
      {c.choices?.length ? <Choices names={c.choices} busy={busy} onPick={submit} /> : <AnswerInput onSubmit={submit} busy={busy} />}
      <p role="status">{note}</p>
      <div><button type="button" className="btn ghost" onClick={giveUp} disabled={busy}>Give up</button></div>
    </section>
  );
}
