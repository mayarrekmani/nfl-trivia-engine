import type { Clue } from "@/lib/api";
import Icon from "./Icon";
import Photo from "./Photo";

/** The clues released so far. New ones are announced. */
export default function ClueList({ clues }: { clues: Clue[] }) {
  return (
    <section className="card" aria-labelledby="clues-h">
      <h2 id="clues-h">Clues</h2>
      <ol className="clues" aria-live="polite">
        {clues.map((c) => (
          <li key={c.kind}>
            <h3>{c.title}</h3>
            {c.lines.map((l) => <p key={l}>{l}</p>)}
            {c.image && (
              <div className="headshot">
                <Photo url={c.image} alt="Photo of the mystery player" fallback={<div className="fallback" role="img" aria-label="Photo unavailable"><Icon name="user" /></div>} />
              </div>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}
