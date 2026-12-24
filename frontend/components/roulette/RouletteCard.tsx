import type { Category, Challenge } from "@/lib/api";
import Timer from "@/components/Timer";

/** Challenge card: the target number is the headline. Nothing here names an eligible player. */
export default function RouletteCard({ c, cats, over, offsetMs, onExpire }: { c: Challenge; cats: Category[]; over?: boolean; offsetMs: number; onExpire: () => void }) {
  const cat = cats.find((x) => x.key === c.stat_category);
  const scope = c.scope === "season" ? (c.season ? `in ${c.season}` : ", any one season") : c.season_range ? `${c.season_range[0]} to ${c.season_range[1]}` : "";
  return (
    <article className={`card ${over ? "over" : ""}`} aria-labelledby="challenge-prompt">
      <div className="r-head">
        {c.threshold != null && <span className="hero">{c.threshold.toLocaleString()}+</span>}
        <span className="what">{cat?.label.toLowerCase() ?? c.stat_category}{c.position && `, ${c.position}`}</span>
      </div>
      <p className="r-sub">{c.scope === "season" ? "Single season" : "Career"}{scope.startsWith(",") ? "" : " "}{scope}</p>
      <div className="row">
        <span className="chip">{c.difficulty}</span>
        {c.team ? <><span className="chip">{c.team.team_id}</span><span>{c.team.name}</span></> : <span className="muted">Any team</span>}
      </div>
      <h2 id="challenge-prompt">{c.prompt}</h2>
      <p>{c.rules_text}</p>
      {c.reference_player && !c.rules_text.includes(c.reference_player.name) && <p className="muted small">{c.reference_player.name} is excluded.</p>}
      {c.eligible_count != null && <p className="muted small">{c.eligible_count} eligible</p>}
      {c.ends_at && !over && <Timer key={c.challenge_id} startsAt={c.starts_at} endsAt={c.ends_at} offsetMs={offsetMs} onExpire={onExpire} />}
    </article>
  );
}
