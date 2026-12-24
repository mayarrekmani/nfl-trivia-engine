"use client";
import DifficultyPicker from "@/components/DifficultyPicker";
import { useEffect, useState } from "react";
import RewardSlot from "@/components/arcade/RewardSlot";
import ErrorPanel from "@/components/ErrorPanel";
import GridBoard, { type Guess } from "@/components/GridBoard";
import Scorebug from "@/components/Scorebug";
import { api, ApiError, type Grid } from "@/lib/api";

const KEY = "nfl-trivia-session-grid";

export default function GridPage() {
  const [grid, setGrid] = useState<Grid | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);

  const act = async (fn: () => Promise<void>) => {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry.")); }
    finally { setBusy(false); }
  };
  const start = () => act(async () => {
    const stored = sessionStorage.getItem(KEY) ?? undefined;
    const g = await api.gridStart(stored).catch((e) => {
      if (e instanceof ApiError && e.status === 404 && stored) return api.gridStart();
      throw e;
    });
    sessionStorage.setItem(KEY, g.session_id);
    setGrid(g); setNote(null);
  });
  const guess: Guess = (row, col, a) => void act(async () => {
    if (!grid) return;
    const r = await api.gridGuess(grid.challenge_id, row, col, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    setGrid(r); setNote({ ok: r.result === "correct", text: r.message });
  });
  const finish = () => void act(async () => { if (grid) setGrid(await api.gridFinish(grid.challenge_id)); });

  useEffect(() => {
    if (!new URLSearchParams(window.location.search).has("play")) return;
    window.history.replaceState(null, "", window.location.pathname);
    void start(); // eslint-disable-line react-hooks/set-state-in-effect
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      <h1>Grid</h1>
      {error && <ErrorPanel error={error} />}
      <div className="stack grid-page">
        {!grid && (
          <div className="card">
            <p>Nine squares, nine guesses. Each square needs a player who meets its row and its column. The fewer players fit a square, the more it is worth.</p>
            <DifficultyPicker />
            <button type="button" className="btn" onClick={start} disabled={busy}>Start a grid</button>
          </div>
        )}
        {grid && <GridBoard key={grid.challenge_id} grid={grid} busy={busy} note={note} onGuess={guess} onFinish={finish} />}
        {grid?.over && <><RewardSlot id={grid.challenge_id} /><DifficultyPicker /><div><button type="button" className="btn" data-next onClick={start} disabled={busy}>New grid</button></div></>}
        <Scorebug stats={grid?.stats ?? null} />
      </div>
    </>
  );
}
