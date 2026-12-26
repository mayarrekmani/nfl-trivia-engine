"use client";
import { useState } from "react";

const reveal = (el: HTMLElement | null) => el?.scrollIntoView({ block: "nearest" });
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import type { Grid, GridLabel } from "@/lib/api";
import Crest from "./Crest";
import Face from "./Face";
import External from "@/components/External";

export type Guess = (row: number, col: number, a: Answer) => void;

/** A team or college is its crest; anything else (milestone, draft, position) stays words. */
const head = (l: GridLabel) => (l.kind === "team" || l.kind === "college" ? <Crest label={l} /> : l.label);

/** The nine squares, the answer box for the chosen one, and after the round a few answers that fit. */
export default function GridBoard({ grid, busy, note, onGuess, onFinish }: {
  grid: Grid; busy?: boolean; note: { ok: boolean; text: string } | null; onGuess: Guess; onFinish: () => void;
}) {
  const [at, setAt] = useState<[number, number] | null>(null);
  const cell = (r: number, c: number) => grid.cells[r * 3 + c];
  const name = (r: number, c: number) => `${grid.rows[r].label} and ${grid.cols[c].label}`;
  const open = at && !grid.over && !cell(at[0], at[1]).player_id;
  const missed = grid.cells.filter((c) => !c.player_id);

  return (
    <div className="stack">
      <p className="muted small">{grid.over ? "Round over." : `${grid.guesses_left} guesses left.`} Statistics run through {grid.cutoff}.</p>
      <table className="grid">
        <caption className="sr-only">Grid: choose a square, then name a player for its row and column</caption>
        <thead><tr><td />{grid.cols.map((c) => <th key={c.label} scope="col">{head(c)}</th>)}</tr></thead>
        <tbody>
          {grid.rows.map((row, r) => (
            <tr key={row.label}>
              <th scope="row">{head(row)}</th>
              {grid.cols.map((col, c) => {
                const got = cell(r, c);
                const picked = at?.[0] === r && at?.[1] === c;
                return (
                  <td key={col.label}>
                    {got.player_id ? (
                      <div className="square done"><Face url={got.picture} /><strong>{got.name}</strong><span>+{got.points}, {got.eligible} fit</span></div>
                    ) : (
                      <button type="button" className={`square ${picked ? "on" : ""}`} disabled={grid.over} aria-pressed={picked}
                        aria-label={`${name(r, c)}: empty${got.eligible != null ? `, ${got.eligible} fit` : ""}`} onClick={() => setAt([r, c])}>
                        {got.eligible != null ? `${got.eligible} fit` : "+"}
                      </button>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      {grid.cells.map((c) => c.credit && <p key={c.player_id} className="muted small">Photo of {c.name}: <External href={c.credit_url}>{c.credit}</External></p>)}
      {open && <div className="grid-input" ref={reveal}><AnswerInput key={`${at[0]},${at[1]}`} label={`Player for ${name(at[0], at[1])}`} busy={busy} onSubmit={(a) => onGuess(at[0], at[1], a)} /></div>}
      <p role="status" className={note ? (note.ok ? "ok" : "bad") : "muted"}>{note?.text ?? (grid.over ? "" : "Choose a square.")}</p>
      {!grid.over && <div><button type="button" className="btn ghost" onClick={onFinish} disabled={busy}>Give up</button></div>}
      {grid.over && missed.length > 0 && (
        <section className="card" aria-labelledby="missed-h">
          <h2 id="missed-h">Some who fit</h2>
          {missed.map((c) => <p key={`${c.row},${c.col}`}><strong>{name(c.row, c.col)}:</strong> {c.examples?.join(", ")}</p>)}
        </section>
      )}
    </div>
  );
}
