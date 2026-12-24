"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import Countdown from "@/components/Countdown";
import DailyRound from "@/components/DailyRound";
import ErrorPanel from "@/components/ErrorPanel";
import GridBoard, { type Guess } from "@/components/GridBoard";
import ShareResult from "@/components/ShareResult";
import Skeleton from "@/components/Skeleton";
import { signedIn } from "@/lib/account";
import { api, ApiError, type Challenge, type DailyState, type Grid } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import { recordDay, streakOn } from "@/lib/streak";
import { APP_NAME } from "@/lib/brand";

const SESSION = "nfl-trivia-daily"; // localStorage: the same rounds after closing the tab
const GRID = "nfl-trivia-daily-grid";
const asError = (e: unknown) => (e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry."));
const stored = (key: string) => localStorage.getItem(key) ?? undefined;

/** Runs a call with the stored session, and once more without it when the server no longer has it. */
async function withSession<T>(key: string, call: (id?: string) => Promise<T>): Promise<T> {
  const id = stored(key);
  try { return await call(id); } catch (e) {
    if (!(id && e instanceof ApiError && e.status === 404)) throw e;
    localStorage.removeItem(key);
    return call();
  }
}

export default function Daily() {
  const connections = useMeta()?.features?.includes("connections");
  const [state, setState] = useState<DailyState | null>(null);
  const [round, setRound] = useState<Challenge | null>(null);
  const [grid, setGrid] = useState<Grid | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [streak, setStreak] = useState(0);
  const [sid, setSid] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  const load = useCallback(async () => {
    try {
      const s = await withSession(SESSION, api.dailyState);
      setState(s); setRound(null); setError(null); setSid(stored(SESSION));
      const local = s.rounds.every((r) => r.done && !r.gave_up) ? recordDay(s.date) : streakOn(s.date);
      setStreak(s.streak ?? local); // signed in: the server counts every device
    } catch (e) { setError(asError(e)); }
  }, []);
  useEffect(() => { void load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  const act = async (fn: () => Promise<void>) => {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(asError(e)); } finally { setBusy(false); }
  };
  const next = state ? state.rounds.findIndex((r) => !r.done) : -1;
  const play = () => act(async () => {
    const c = await withSession(SESSION, (id) => api.dailyStart(next, id));
    localStorage.setItem(SESSION, c.session_id);
    setRound(c);
  });
  const showGrid = (g: Grid) => {
    setGrid(g);
    if (!g.over || !state) return;
    setStreak(recordDay(state.date));
    if (signedIn()) api.dailyState().then((s) => { if (s.streak !== null) setStreak(s.streak); }, () => {});
  };
  const openGrid = () => act(async () => {
    const g = await withSession(GRID, (id) => api.gridStart(id, true));
    localStorage.setItem(GRID, g.session_id);
    setNote(null); showGrid(g);
  });
  const guess: Guess = (row, col, a) => void act(async () => {
    if (!grid) return;
    const r = await api.gridGuess(grid.challenge_id, row, col, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    showGrid(r); setNote({ ok: r.result === "correct", text: r.message });
  });
  const giveUpGrid = () => void act(async () => { if (grid) showGrid(await api.gridFinish(grid.challenge_id)); });

  const marks = state?.rounds.map((r) => (r.solved ? "🟩" : "🟥")).join("") ?? "";
  const gridMarks = grid ? [0, 1, 2].map((r) => [0, 1, 2].map((c) => (grid.cells[r * 3 + c].player_id ? "🟩" : "⬜")).join("")).join("\n") : "";

  return (
    <>
      <h1>Daily Challenge</h1>
      {error && <ErrorPanel error={error} onRetry={load} />}
      {!state && !error && <Skeleton lines={4} />}
      {state && (
        <div className="stack dream">
          <p>{state.date}. Streak: <strong className="num">{streak}</strong> {streak === 1 ? "day" : "days"}.</p>
          {next >= 0 && !round && (
            <section className="card">
              <h2>Round {next + 1} of {state.rounds.length}</h2>
              <p>Everyone gets the same rounds today, and each can be played once.</p>
              <div><button type="button" className="btn" data-next onClick={play} disabled={busy}>Play round {next + 1}</button></div>
            </section>
          )}
          {round && <DailyRound key={round.challenge_id} challenge={round} onDone={load} />}
          {next < 0 && sid && (
            <section className="card" aria-labelledby="done-h">
              <h2 id="done-h">Today: {state.rounds.filter((r) => r.solved).length} of {state.rounds.length}</h2>
              <ShareResult sessionId={sid} kind="daily" title={`${APP_NAME} Daily`} marks={marks} />
            </section>
          )}
          <Countdown key={state.date} seconds={state.seconds_to_next} />
          {connections && <p><Link href="/connections">Daily Connections</Link>: four players, one link, one guess.</p>}
          <h2>Daily Grid</h2>
          {!grid && <div><button type="button" className="btn" onClick={openGrid} disabled={busy}>Open today&apos;s grid</button></div>}
          {grid && <GridBoard grid={grid} busy={busy} note={note} onGuess={guess} onFinish={giveUpGrid} />}
          {grid?.over && <div className="card"><ShareResult sessionId={grid.session_id} kind="grid" title={`${APP_NAME} Grid`} marks={gridMarks} /></div>}
        </div>
      )}
    </>
  );
}
