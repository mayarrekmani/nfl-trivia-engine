"use client";
import DifficultyPicker from "@/components/DifficultyPicker";
import { useEffect, useRef, useState } from "react";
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
import { useArcade } from "@/lib/arcade";
import { APP_NAME } from "@/lib/brand";
import { useAct } from "@/lib/useAct";

const BEST = "nfl-trivia-endless-best";
const RUN = "huddle-endless-run", INTRO = "huddle-endless-intro";
const get = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const put = (k: string, v: string | null) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* not remembered */ } };
const readBest = () => { try { return Number(localStorage.getItem(BEST)) || 0; } catch { return 0; } };

export default function Endless() {
  const [run, setRun] = useState<Run | null>(null);
  const [over, setOver] = useState<{ reveal: RevealData; summary: string; outcome: Outcome } | null>(null);
  const [done, setDone] = useState<{ best: number; record: boolean } | null>(null);
  const [clues, setClues] = useState<Clue[] | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string; n: number } | null>(null);
  const { act, retry, error, busy } = useAct();
  const [copied, setCopied] = useState("");
  const [intro, setIntro] = useState(false);
  const booted = useRef(false);
  const wanted = useRef(false); // arrived by Play
  const c = run?.challenge;
  const { reward } = useArcade();

  // The last round is paid just after it ends, so read the totals again when a payment lands (R926).
  const finished = done ? run?.session_id : undefined;
  useEffect(() => {
    if (!finished) return;
    let stale = false; // Play again may start before this answers
    api.endlessState(finished).then((r) => { if (!stale) setRun(r); }, () => {});
    return () => { stale = true; };
  }, [finished, reward]);

  const show = (r: Run) => {
    put(RUN, r.session_id);
    wanted.current = false; // Play has had its run
    setRun(r); setOver(null); setDone(null); setClues(null); setNote(null); setCopied("");
    setIntro(!get(INTRO));
  };
  const step = (session_id?: string) => act(async () => show(await api.endlessNext(session_id)));
  const finishRun = (r: Run) => {
    const best = readBest();
    put(BEST, String(Math.max(best, r.score)));
    put(RUN, null);
    setDone({ best: Math.max(best, r.score), record: r.score > best });
  };

  // A reload, or Play again from the hub, goes back to the run in progress (R910). Play with none starts one.
  // shortcut: two tabs share one run and Next in one can cost the other a life, key it per tab if reported
  const boot = () => {
    const play = wanted.current;
    void act(async () => {
      const id = get(RUN);
      const r = id ? await api.endlessState(id).catch((e) => { if (e instanceof ApiError && e.status === 404) return null; throw e; }) : null;
      if (r?.challenge) return show(r);
      if (r && r.lives > 0) return show(await api.endlessNext(r.session_id));
      put(RUN, null);
      if (r && !play) { show(r); finishRun(r); return; } // reloaded before reading how it ended
      if (r) put(BEST, String(Math.max(readBest(), r.score))); // Play again must not lose a best never read
      if (play) show(await api.endlessNext());
    });
  };
  useEffect(() => {
    if (booted.current) return;
    booted.current = true;
    wanted.current = new URLSearchParams(location.search).has("play");
    if (wanted.current) window.history.replaceState(null, "", location.pathname);
    boot();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const finishStep = async (reveal: RevealData, summary: string, outcome: Outcome) => {
    put(INTRO, "1"); setIntro(false);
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
    finishRun(run);
  };
  const share = async () => {
    const text = `${APP_NAME} Endless: ${run!.score} points, ${run!.correct} correct\n${location.origin}/endless`;
    await navigator.clipboard.writeText(text).then(() => setCopied("Copied."), () => setCopied(text));
  };
  const shown = clues ?? c?.clues ?? [];

  return (
    <>
      <h1>Endless</h1>
      {error && <ErrorPanel error={error} onRetry={() => (get(RUN) ? boot() : retry())} />}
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
          {!done && <button type="button" className="btn ghost" onClick={() => void step()} disabled={busy}>New run</button>}
        </p>
      )}
      {intro && !over && !done && c && <p className="a-intro">Your first run: name the player. One guess each and three lives, so a miss or a pass costs one.</p>}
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
          {run.summary && (
            <>
              <p className="num">{run.summary.accuracy}% right of {run.summary.answered}{run.summary.xp > 0 && `. Earned ${run.summary.xp} XP and ${run.summary.coins} coins`}.</p>
              {run.summary.missed.length > 0 && (
                <details>
                  <summary>Review missed answers ({run.summary.missed.length})</summary>
                  <ul>{run.summary.missed.map((m) => <li key={m.number}>{m.number}. {m.prompt} <strong>{m.answer}</strong></li>)}</ul>
                </details>
              )}
            </>
          )}
          <div className="row">
            <button type="button" className="btn" data-next onClick={() => void step()} disabled={busy}>Play again</button>
            <button type="button" className="btn ghost" onClick={share}>Copy result</button>
          </div>
          <p role="status">{copied}</p>
          <DifficultyPicker />
        </section>
      )}
    </>
  );
}
