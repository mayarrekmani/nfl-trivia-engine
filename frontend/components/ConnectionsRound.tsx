import type { Challenge } from "@/lib/api";
import Icon from "./Icon";

/** Four players and four possible links. One click answers. */
export default function ConnectionsRound({ challenge: c, busy, onPick }: { challenge: Challenge; busy?: boolean; onPick?: (option: string) => void }) {
  return (
    <div className="stack">
      <ul className="faces">
        {c.players?.map((p) => (
          <li key={p.name}>
            {p.headshot_url
              // Plain img on purpose: linked headshots are never proxied, stored or optimised.
              // eslint-disable-next-line @next/next/no-img-element
              ? <img src={p.headshot_url} alt="" referrerPolicy="no-referrer" />
              : <span className="pcard-none"><Icon name="user" /></span>}
            <span>{p.name}</span>
          </li>
        ))}
      </ul>
      {onPick && (
        <div className="choices" role="group" aria-label="What connects them">
          {c.options?.map((o) => <button key={o} type="button" className="btn ghost" disabled={busy} onClick={() => onPick(o)}>{o}</button>)}
        </div>
      )}
    </div>
  );
}
