import type { Challenge } from "@/lib/api";
import Icon from "./Icon";
import Photo from "./Photo";

/** Four players and four possible links. One click answers. */
export default function ConnectionsRound({ challenge: c, busy, onPick }: { challenge: Challenge; busy?: boolean; onPick?: (option: string) => void }) {
  return (
    <div className="stack">
      <ul className="faces">
        {c.players?.map((p) => (
          <li key={p.name}>
            <Photo url={p.headshot_url} fallback={<span className="pcard-none"><Icon name="user" /></span>} />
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
