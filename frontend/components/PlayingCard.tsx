import type { Card } from "@/lib/api";
import Icon from "./Icon";

/** A collectible card: our own frame, the linked headshot, facts from the data. The tier is written out. */
export default function PlayingCard({ card: c, fresh }: { card: Card; fresh?: boolean }) {
  return (
    <article className={`pcard tier-${c.tier.toLowerCase()} ${fresh ? "fresh" : ""}`} aria-label={`${c.name}, ${c.tier} card`}>
      <p className="pcard-tier">{fresh ? "New card: " : ""}{c.tier}</p>
      {c.headshot_url
        // Plain img on purpose: linked headshots are never proxied, stored or optimised.
        // eslint-disable-next-line @next/next/no-img-element
        ? <img src={c.headshot_url} alt="" loading="lazy" referrerPolicy="no-referrer" />
        : <div className="pcard-none"><Icon name="user" /></div>}
      <h3>{c.name}</h3>
      <p className="small">{c.position}{c.team ? `, ${c.team}` : ""}<br />{c.years}<br />Career to date</p>
      <ul className="small">{c.stats.map((s) => <li key={s}>{s}</li>)}</ul>
    </article>
  );
}
