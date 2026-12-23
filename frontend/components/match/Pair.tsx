import type { Pairing } from "@/lib/api";

function Side({ name, rating, power, max, theirs }: { name: string | null; rating: number; power?: number; max: number; theirs?: boolean }) {
  return (
    <div className={`side${theirs ? " theirs" : ""}`}>
      <strong>{name ?? "Empty"}</strong>
      <span className="num small">{name ? `${rating} rated` : "no card"}{power != null && `, ${power.toFixed(1)} power`}</span>
      <i className="bar-fill" aria-hidden="true" style={{ "--v": `${(100 * (power ?? rating)) / max}%` } as React.CSSProperties} />
    </div>
  );
}

/** One position matchup: your card, the slot, theirs. `verdict` is written out, never colour alone. */
export default function Pair({ p, max, powers, verdict, winner, delay = 0 }: {
  p: Pick<Pairing, "slot" | "name" | "their_name" | "rating" | "their_rating"> & Partial<Pick<Pairing, "ours" | "theirs" | "boost">>;
  max: number; powers?: boolean; verdict?: string; winner?: "ours" | "theirs"; delay?: number;
}) {
  return (
    <li className={`pair${winner ? ` win-${winner}` : ""}`} style={{ animationDelay: `${delay}ms` }}>
      <Side name={p.name} rating={p.rating} power={powers ? p.ours : undefined} max={max} />
      <div className="mid">
        <b>{p.slot}</b>
        {!!p.boost && <span className="small">Boost +{p.boost.toFixed(1)}</span>}
        {verdict && <span className="small">{verdict}</span>}
      </div>
      <Side name={p.their_name} rating={p.their_rating} power={powers ? p.theirs : undefined} max={max} theirs />
    </li>
  );
}
