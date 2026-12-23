import type { SeasonView } from "@/lib/api";

/** Finished seasons, a drawn trophy for each championship. */
export default function Trophies({ history }: { history: SeasonView["history"] }) {
  const done = history.filter((x) => x.status === "finished").reverse();
  if (!done.length) return null;
  return (
    <section className="card stack" aria-labelledby="seasons-h">
      <h2 id="seasons-h">Seasons</h2>
      <ul className="trophies">
        {done.map((x) => (
          <li key={x.number} className={x.champion ? "got" : undefined}>
            {x.champion && (
              <svg className="trophy" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10v6a5 5 0 0 1-4 4.9V18h4v3H7v-3h4v-4.1A5 5 0 0 1 7 9zM7 5H3c0 4 2 5 4 5M17 5h4c0 4-2 5-4 5" /></svg>
            )}
            <strong>Season {x.number}: {x.wins}-{x.losses}</strong>
            <span className="small">{x.champion ? "Champion" : "Finished"}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
