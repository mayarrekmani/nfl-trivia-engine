"use client";
import { useAct } from "@/lib/useAct";
import DifficultyPicker from "@/components/DifficultyPicker";
import { useEffect, useState } from "react";
import RewardSlot from "@/components/arcade/RewardSlot";
import ErrorPanel from "@/components/ErrorPanel";
import GridBoard, { type Guess } from "@/components/GridBoard";
import Scorebug from "@/components/Scorebug";
import { api, ApiError, type Grid } from "@/lib/api";

const KEY = "nfl-trivia-session-grid";
const OPEN = "huddle-grid"; // the challenge on the table, for a reload

export default function GridPage() {
  const [grid, setGrid] = useState<Grid | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);

  const { act, retry, error, busy } = useAct();
  const start = () => act(async () => {
    const stored = sessionStorage.getItem(KEY) ?? undefined;
    const g = await api.gridStart(stored).catch((e) => {
      if (e instanceof ApiError && e.status === 404 && stored) return api.gridStart();
      throw e;
    });
    sessionStorage.setItem(KEY, g.session_id);
    sessionStorage.setItem(OPEN, g.challenge_id);
    setGrid(g); setNote(null);
  });
  const guess: Guess = (row, col, a) => void act(async () => {
    if (!grid) return;
    const r = await api.gridGuess(grid.challenge_id, row, col, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    setGrid(r); setNote({ ok: r.result === "correct", text: r.message });
  });
  const finish = () => void act(async () => { if (grid) setGrid(await api.gridFinish(grid.challenge_id)); });

  useEffect(() => {
    const id = sessionStorage.getItem(OPEN);
    if (id) void act(async () => setGrid(await api.gridState(id).catch((e) => { if (e instanceof ApiError && e.status === 404) return null; throw e; })));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      <h1>Grid</h1>
      {error && <ErrorPanel error={error} onRetry={retry} />}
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
