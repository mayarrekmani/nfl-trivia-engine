import type { Challenge } from "@/lib/api";
import Skeleton from "./Skeleton";
import Timer from "./Timer";
import StatusMessage from "./StatusMessage";

/** The challenge: prompt, rules, team chip, reference player. Timed rounds show the timer. Children go below. */
export default function ChallengeCard({ challenge, loading, over, offsetMs = 0, onExpire, statLabel, children }: {
  challenge: Challenge | null; statLabel?: string; loading?: boolean; over?: boolean; offsetMs?: number; onExpire?: () => void; children?: React.ReactNode;
}) {
  if (!challenge || loading) return <div className="card" aria-busy="true"><Skeleton lines={3} /><StatusMessage>Spinning up the next play</StatusMessage></div>;
  const c = challenge;
  return (
    <article className={`card ${over ? "over" : ""}`} aria-labelledby="challenge-prompt">
      <h2 id="challenge-prompt">{c.prompt}</h2>
      <div className="row">
        <span className="chip">{c.difficulty}</span>
        {c.team && <span className="chip">{c.team.team_id}</span>}
      </div>
      {c.threshold != null && <div className="row" style={{ alignItems: "baseline" }}><span className="hero">{c.threshold.toLocaleString()}+</span>{statLabel && <span className="what">{statLabel}</span>}</div>}
      <p>{c.rules_text}</p>
      {c.reference_player && !c.rules_text.includes(c.reference_player.name) && <p className="muted small">{c.reference_player.name} is excluded.</p>}
      {c.eligible_count != null && <p className="muted small">{c.eligible_count} eligible</p>}
      {c.ends_at && !over && <Timer key={c.challenge_id} startsAt={c.starts_at} endsAt={c.ends_at} offsetMs={offsetMs} onExpire={onExpire} />}
      {children}
    </article>
  );
}
