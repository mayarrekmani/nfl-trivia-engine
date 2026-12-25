import type { Today } from "@/lib/api";

/** Personal bests, counted by the server. */
export default function Bests({ today }: { today: Today }) {
  const { bests: b, collection: c } = today;
  return (
    <dl className="hub-stats num">
      <div><dt>Best Ultimate Run</dt><dd>{b.run.toLocaleString("en-US")}</dd></div>
      <div><dt>Most wins in a season</dt><dd>{b.season_wins}</dd></div>
      <div><dt>Battle trophies</dt><dd>{b.trophies}</dd></div>
      {c.total > 0 && <div><dt>Collection</dt><dd>{c.owned} of {c.total}</dd></div>}
    </dl>
  );
}
