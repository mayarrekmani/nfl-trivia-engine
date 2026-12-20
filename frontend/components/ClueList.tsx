import type { Clue } from "@/lib/api";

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
              <div className="headshot blurred">
                {/* Plain img on purpose: linked headshots are never proxied, stored or optimised. */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={c.image} alt="Blurred photo of the mystery player" referrerPolicy="no-referrer" />
              </div>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}
