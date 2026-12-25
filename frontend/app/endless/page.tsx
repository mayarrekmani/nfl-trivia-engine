"use client";
import DifficultyPicker from "@/components/DifficultyPicker";
import { useRef, useState } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import { announce } from "@/components/AnswerList";
import ChallengeCard from "@/components/ChallengeCard";
import Choices from "@/components/Choices";
import ClueList from "@/components/ClueList";
import ConnectionsRound from "@/components/ConnectionsRound";
import ErrorPanel from "@/components/ErrorPanel";
import PlayerCard from "@/components/PlayerCard";
import Reveal, { type Outcome } from "@/components/Reveal";
import StatusMessage from "@/components/StatusMessage";
import { api, ApiError, type Clue, type Reveal as RevealData, type Run } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";

const BEST = "nfl-trivia-endless-best";
const readBest = () => { try { return Number(localStorage.getItem(BEST)) || 0; } catch { return 0; } };

export default function Endless() {
  // shortcut: a reload starts a new run, keep the session in sessionStorage if players ask to resume
  const [run, setRun] = useState<Run | null>(null);
  const [over, setOver] = useState<{ reveal: RevealData; summary: string; outcome: Outcome } | null>(null);
  const [done, setDone] = useState<{ best: number; record: boolean } | null>(null);
  const [clues, setClues] = useState<Clue[] | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string; n: number } | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState("");
  const working = useRef(false);
  const c = run?.challenge;

  const act = async (fn: () => Promise<void>) => {
    if (working.current) return; // a second click must not skip a step and cost a life
    working.current = true; setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry.")); }
    finally { working.current = false; setBusy(false); }
  };
  const step = (session_id?: string) => act(async () => {
    const r = await api.endlessNext(session_id);
    setRun(r); setOver(null); setDone(null); setClues(null); setNote(null); setCopied("");
  });
  const finishStep = async (reveal: RevealData, summary: string, outcome: Outcome) => {
    setOver({ reveal, summary, outcome });
    setRun({ ...(await api.endlessState(run!.session_id)), challenge: c });
  };
  const submit = (a: Answer) => void act(async () => {
    if (!c) return;
    const r = await api.validate(c.challenge_id, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    const text = c.mode === "connections" ? (r.result === "correct" ? `Good: ${a.label}. +${r.points}.` : "Wrong.") : announce(r, a.label, c);
    setNote({ ok: r.result === "correct", text, n: (note?.n ?? 0) + 1 });
    if (r.round_over && r.reveal) await finishStep(r.reveal, r.result === "correct" ? text : `${text} You lost a life.`, r.result === "correct" ? "right" : "wrong");
  });
  const giveUp = () => void act(async () => { if (c) await finishStep(await api.reveal(c.challenge_id), "Passed. You lost a life.", "gaveup"); });
  const ask = () => void act(async () => { if (c) setClues((await api.clue(c.challenge_id)).clues); });
  const next = () => {
    if (!run) return;
    if (run.lives > 0) return void step(run.session_id);
    const best = readBest();
    try { localStorage.setItem(BEST, String(Math.max(best, run.score))); } catch { /* not remembered */ }
    setDone({ best: Math.max(best, run.score), record: run.score > best });
  };
  const share = async () => {
    const text = `${APP_NAME} Endless: ${run!.score} points, ${run!.correct} correct\n${location.origin}/endless`;
    await navigator.clipboard.writeText(text).then(() => setCopied("Copied."), () => setCopied(text));
  };
  const shown = clues ?? c?.clues ?? [];

  return (
    <>
      <h1>Endless</h1>
      {error && <ErrorPanel error={error} />}
      {!run && (
        <div className="card">
          <p>Three lives, one guess per question. Questions get harder and every correct answer in a row is worth more.</p>
          <DifficultyPicker />
          <button type="button" className="btn" onClick={() => void step()} disabled={busy}>Start a run</button>
        </div>
      )}
      {run && (
        <p className="row num" role="status">
          <span className="chip">Lives {run.lives} of 3</span>
          <span>Question {run.step}</span>
          <span>Score {run.score.toLocaleString("en-US")}</span>
          <span>Next correct pays x{run.multiplier}</span>
        </p>
      )}
      {run && !done && c && (
        <div className="play">
          {/* gone once over, so the Next button stays on screen on a phone */}
          {!over && <div className="a-challenge"><ChallengeCard key={c.challenge_id} challenge={c} /></div>}
          {!over && (
            <div className="a-input stack">
              {c.mode === "connections"
                ? <ConnectionsRound challenge={c} busy={busy} onPick={(o) => submit({ answer: o, label: o })} />
                : c.choices?.length
                  ? <Choices names={c.choices} busy={busy} onPick={submit} />
                  : <AnswerInput key={c.challenge_id} onSubmit={submit} busy={busy} />}
              <StatusMessage tone={note?.ok ? "ok" : note ? "bad" : undefined}>{note?.text}</StatusMessage>
              <div className="row">
                {c.mode === "career_detective" && <button type="button" className="btn" onClick={ask} aria-disabled={busy || shown.at(-1)?.kind === "photo"}>Next clue</button>}
                <button type="button" className="btn ghost" onClick={giveUp} disabled={busy}>Pass (costs a life)</button>
              </div>
            </div>
          )}
          {over && (
            <div className="a-input">
              <Reveal outcome={over.outcome} key={c.challenge_id} challengeId={c.challenge_id} reveal={over.reveal} summary={over.summary} headshotUrl={c.headshot_url}
                nextBusy={busy} level={false} onNext={next} nextLabel={run.lives > 0 ? "Next question" : "See your run"} />
            </div>
          )}
          {!over && (
            <div className="a-side">
              {c.mode === "player_identification" && <div className="a-player"><PlayerCard headshotUrl={c.headshot_url} /></div>}
              {c.mode === "career_detective" && <div className="a-player"><ClueList clues={shown} /></div>}
            </div>
          )}
        </div>
      )}
      {run && done && (
        <section className="card stack" aria-labelledby="run-h">
          <h2 id="run-h" tabIndex={-1} ref={(el) => el?.focus()}>Run over: {run.score.toLocaleString("en-US")} points</h2>
          <p>{run.correct} correct, longest run of {run.best_streak}. {done.record ? "A new personal best!" : `Your best is ${done.best.toLocaleString("en-US")}.`}</p>
          <div className="row">
            <button type="button" className="btn" data-next onClick={() => void step()} disabled={busy}>New run</button>
            <button type="button" className="btn ghost" onClick={share}>Copy result</button>
          </div>
          <p role="status">{copied}</p>
          <DifficultyPicker />
        </section>
      )}
    </>
  );
}
