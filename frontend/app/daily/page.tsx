"use client";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import Countdown from "@/components/Countdown";
import DailyRound from "@/components/DailyRound";
import ErrorPanel from "@/components/ErrorPanel";
import GridBoard, { type Guess } from "@/components/GridBoard";
import ShareResult from "@/components/ShareResult";
import Skeleton from "@/components/Skeleton";
import { signedIn } from "@/lib/account";
import { api, ApiError, type Challenge, type DailyRun, type DailyState, type Grid } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import { recordDay, streakOn } from "@/lib/streak";
import { APP_NAME } from "@/lib/brand";
import ButtonLink from "@/components/ButtonLink";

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
  const [run, setRun] = useState<DailyRun | null>(null);
  const router = useRouter();
  const [grid, setGrid] = useState<Grid | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [streak, setStreak] = useState(0);
  const [sid, setSid] = useState<string>();
  const [rank, setRank] = useState<number | null>(null);
  const over = !!run?.over;
  useEffect(() => { // only signed-in players rank; a failed read just leaves the line out
    if (over && signedIn()) api.board("daily", "daily").then((b) => setRank(b.you?.rank ?? null), () => {});
  }, [over]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  const load = useCallback(async () => {
    try {
      const s = await withSession(SESSION, api.dailyState);
      setState(s); setRun(s.run); setRound(null); setError(null); setSid(stored(SESSION));
      const local = s.run?.counts ? recordDay(s.date) : streakOn(s.date);
      setStreak(s.streak ?? local); // signed in: the server counts every device
    } catch (e) { setError(asError(e)); }
  }, []);
  useEffect(() => { void load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  const act = async (fn: () => Promise<void>) => {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(asError(e)); } finally { setBusy(false); }
  };
  /** The step on the table or the next one; a finished run goes to the leaderboard. */
  const play = () => act(async () => {
    const r = await withSession(SESSION, api.dailyRun);
    localStorage.setItem(SESSION, r.session_id);
    setSid(r.session_id); setRun(r);
    if (state && r.counts) setStreak(recordDay(state.date));
    if (r.challenge) return setRound(r.challenge);
    router.push("/leaderboard");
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

  const marks = run?.marks.map((won) => (won ? "🟩" : "🟥")).join("") ?? "";
  const gridMarks = grid ? [0, 1, 2].map((r) => [0, 1, 2].map((c) => (grid.cells[r * 3 + c].player_id ? "🟩" : "⬜")).join("")).join("\n") : "";

  return (
    <>
      <h1>Daily Challenge</h1>
      {error && <ErrorPanel error={error} onRetry={load} />}
      {!state && !error && <Skeleton lines={4} />}
      {/* the new site can be live a few minutes before the new server */}
      {state && !state.prizes && <p>The Daily is being updated. Try again in a few minutes.</p>}
      {state?.prizes && (
        <div className="stack dream">
          <p>{state.date}. Streak: <strong className="num">{streak}</strong> {streak === 1 ? "day" : "days"}.</p>
          {state.prizes.map((z) => (
            <section key={z.id} className="card prize" aria-label="Your prize">
              <h2>You finished #{z.rank} on {z.day}</h2>
              <p>Your Ultimate pack is waiting: five cards, the first Elite or better.</p>
              <div><ButtonLink variant="primary" href="/packs">Claim your Ultimate pack</ButtonLink></div>
            </section>
          ))}
          <h2>Ultimate Run</h2>
          <ul className="rules">
            <li>Hard questions, three lives, one guess each, no end. Everyone gets the same run today.</li>
            <li>{run?.over ? <strong>Done for today.</strong> : run ? <strong>In progress.</strong> : <strong>Not played yet today.</strong>} It pays the most XP and coins.</li>
            <li>Prize: the top three scores of the day each get one Ultimate pack, settled after midnight Toronto time. Only signed-in players are ranked.</li>
          </ul>
          {run && !run.over && (
            <p className="row num" role="status">
              <span className="chip">Lives {run.lives} of 3</span>
              <span>Question {run.step}</span>
              <span>Score {run.score.toLocaleString("en-US")}</span>
            </p>
          )}
          {!round && !run?.over && (
            <section className="card">
              <div><button type="button" className="btn" data-next onClick={play} disabled={busy}>{run ? "Carry on" : "Start the run"}</button></div>
            </section>
          )}
          {round && <DailyRound key={round.challenge_id} challenge={round} lives={run?.lives ?? 3} onDone={() => { setRound(null); void play(); }} />}
          {run?.over && sid && (
            <section className="card stack" aria-labelledby="done-h">
              <h3 id="done-h">Today&apos;s run: {run.score.toLocaleString("en-US")} points</h3>
              <p>{run.correct} correct of {run.step}.</p>
              <p>{rank !== null ? <>Your rank today: <strong className="num">#{rank}</strong>{rank <= 3 ? ", in a prize place so far" : ""}.</> : signedIn() ? "Score a point to be ranked." : "Log in before your next run to be ranked."}</p>
              {rank === null && !signedIn() && <div><ButtonLink href="/account">Log in</ButtonLink></div>}
              <ShareResult sessionId={sid} kind="daily" title={`${APP_NAME} Daily`} marks={marks} />
              <div><ButtonLink href="/leaderboard">See the leaderboard</ButtonLink></div>
            </section>
          )}
          <Countdown key={state.date} seconds={state.seconds_to_next} />
          {connections && <div className="row"><ButtonLink href="/connections">Daily Connections</ButtonLink><p>Four players, one link, one guess.</p></div>}
          <h2>Daily Grid</h2>
          {!grid && <div><button type="button" className="btn" onClick={openGrid} disabled={busy}>Open today&apos;s grid</button></div>}
          {grid && <GridBoard grid={grid} busy={busy} note={note} onGuess={guess} onFinish={giveUpGrid} />}
          {grid?.over && <div className="card"><ShareResult sessionId={grid.session_id} kind="grid" title={`${APP_NAME} Grid`} marks={gridMarks} /></div>}
        </div>
      )}
    </>
  );
}
