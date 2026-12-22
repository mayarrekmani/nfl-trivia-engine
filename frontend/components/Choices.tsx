import type { Answer } from "./AnswerInput";

/** The four names of an easy photo round. */
export default function Choices({ names, busy, onPick }: { names: string[]; busy: boolean; onPick: (a: Answer) => void }) {
  return (
    <div className="choices" role="group" aria-label="Choose the player">
      {names.map((n) => <button key={n} type="button" className="btn ghost choice" disabled={busy} onClick={() => onPick({ answer: n, label: n })}>{n}</button>)}
    </div>
  );
}
