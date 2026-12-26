import type { Card } from "@/lib/api";
import Icon from "./Icon";
import Photo from "./Photo";
import External from "@/components/External";

/** A collectible card: our own frame, the linked picture, facts from the data. The tier is written out. */
export default function PlayingCard({ card: c, fresh }: { card: Card; fresh?: boolean }) {
  return (
    <article className={`pcard tier-${c.tier.toLowerCase()} ${fresh ? "fresh" : ""}`} aria-label={`${c.name}, ${c.tier} card`}>
      <p className="pcard-tier">{fresh ? "New card: " : ""}{c.tier}</p>
      <Photo url={c.headshot_url} loading="lazy" fallback={<div className="pcard-none"><Icon name="user" /></div>} />
      <h3>{c.name}</h3>
      <p className="small">{c.position}{c.team ? `, ${c.team}` : ""}<br />{c.years}<br />Career to date</p>
      <ul className="small">{c.stats.map((s) => <li key={s}>{s}</li>)}</ul>
      {c.credit && <p className="small">Photo: <External href={c.credit_url}>{c.credit}</External></p>}
    </article>
  );
}
