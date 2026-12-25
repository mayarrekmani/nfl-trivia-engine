"use client";
import { useAct } from "@/lib/useAct";
import { useState, useRef } from "react";
import ChallengeCard from "@/components/ChallengeCard";
import ConnectionsRound from "@/components/ConnectionsRound";
import ErrorPanel from "@/components/ErrorPanel";
import Reveal from "@/components/Reveal";
import { useLevel } from "@/lib/useLevel";
import { api, ApiError, type Challenge, type Reveal as RevealData } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import { LEVEL_HINT } from "@/components/DifficultyPicker";

const DAILY = "nfl-trivia-daily-connections"; // localStorage: today's one stays played

export default function Connections() {
  const hasDaily = useMeta()?.features?.includes("daily");
  const [c, setC] = useState<Challenge | null>(null);
  const [over, setOver] = useState<{ reveal: RevealData; summary: string; won: boolean } | null>(null);
  const [difficulty, setDifficulty, ready] = useLevel<string>("medium");
  const ahead = useRef<Promise<unknown>>(Promise.resolve()); // the next round being prepared

  const { act, retry, error, busy } = useAct();
  const start = (daily = false) => act(async () => {
    await ahead.current;
    const stored = daily ? localStorage.getItem(DAILY) ?? undefined : c?.session_id;
    const b = { difficulty, daily };
    const next = await api.connections({ ...b, session_id: stored }).catch((e) => {
      if (e instanceof ApiError && stored && (e.status === 404 || e.status === 422)) return api.connections(b);
      if (e instanceof ApiError && e.status === 409 && daily) throw new ApiError(409, "You have played today's Connections. A new one comes tomorrow.");
      throw e;
    });
    if (daily) localStorage.setItem(DAILY, next.session_id);
    setC(next); setOver(null);
  });
  const pick = (option: string) => void act(async () => {
    if (!c) return;
    const r = await api.validate(c.challenge_id, { answer: option }).catch(async (e) => {
      if (!(e instanceof ApiError && e.status === 409 && e.detail === "round already over")) throw e;
      // the answer landed but its reply was lost
      setOver({ reveal: await api.reveal(c.challenge_id), summary: "Your first answer was already in.", won: false });
      return null;
    });
    if (!r?.reveal) return;
    setOver({ reveal: r.reveal, summary: r.result === "correct" ? "Correct." : "Wrong.", won: r.result === "correct" });
    // prepare the next round while the result is read (R620)
    ahead.current = api.connections({ difficulty, session_id: c.session_id, ahead: true }).catch(() => {});
  });

  return (
    <>
      <h1>Connections</h1>
      {error && <ErrorPanel error={error} onRetry={retry} />}
      {!c && (
        <div className="card stack">
          <p>Four players share one thing. Pick it from four choices. You get one guess.</p>
          <label className="stack" style={{ gap: 8 }}>Difficulty
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              {["easy", "medium", "hard", "expert"].map((d) => <option key={d} value={d}>{d[0].toUpperCase() + d.slice(1)}</option>)}
            </select>
            <span className="small">{LEVEL_HINT[difficulty]}</span>
          </label>
          <div className="row">
            <button type="button" className="btn" onClick={() => void start()} disabled={busy || !ready}>Start round</button>
            {hasDaily && <button type="button" className="btn ghost" onClick={() => void start(true)} disabled={busy}>Today&apos;s Connections</button>}
          </div>
        </div>
      )}
      {c && (
        <div className="stack dream">
          <ChallengeCard key={`card-${c.challenge_id}`} challenge={c} />
          <ConnectionsRound challenge={c} busy={busy} onPick={over ? undefined : pick} />
          {over && <Reveal outcome={over.won ? "right" : "wrong"} key={c.challenge_id} challengeId={c.challenge_id} reveal={over.reveal} summary={over.summary} nextBusy={busy} onNext={() => void start()} />}
        </div>
      )}
    </>
  );
}
