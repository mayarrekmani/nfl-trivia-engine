import type { Challenge, ValidateResponse } from "@/lib/api";
import type { Try } from "@/lib/useGame";
import Icon from "./Icon";

/** Why a try did not count. With the challenge it explains eligibility; uses only what the server said about the named player. */
export function reason(r: ValidateResponse, c?: Challenge): string {
  if (r.result === "unknown_player") return "unknown name, nothing counted";
  if (r.result === "duplicate") return "duplicate, already counted";
  if (r.result === "expired") return "too late";
  if (!c) return "incorrect";
  if (c.mode === "player_identification") return "not this player";
  const why: string[] = [];
  if (c.threshold != null && (r.value ?? 0) < c.threshold) why.push(`too low: ${(r.value ?? 0).toLocaleString()}, needs ${c.threshold.toLocaleString()}`);
  // Only the chosen season range counts, so say that rather than "never".
  if (c.team && r.played_for_team === false) why.push(c.scope === "season" ? `no games for ${c.team.team_id} in ${c.season}` : `no games for ${c.team.team_id} from ${c.season_range?.[0] ?? 1999} to ${c.season_range?.[1] ?? c.season_cutoff ?? ""}`.trim());
  return why.join("; ") || "not an eligible answer";
}

/** Text shown and announced after an answer. */
export function announce(r: ValidateResponse, label: string, c?: Challenge): string {
  const name = r.player?.name ?? label;
  if (r.result === "correct") return `Good: ${name}${r.value != null ? `, ${r.value.toLocaleString()}` : ""}. +${r.points}, streak x${r.stats.streak}.`;
  if (r.result === "unknown_player") return "No player by that name. Try the full name; nothing counted.";
  if (r.result === "duplicate") return `${name} already counted. No points, streak kept.`;
  if (r.result === "expired") return "Time. The round is over.";
  if (c?.mode === "player_identification") { const n = r.attempts_left ?? 0; return r.round_over ? "Not this player. No attempts left." : `Not this player. ${n} ${n === 1 ? "attempt" : "attempts"} left.`; }
  return `${name} does not count: ${reason(r, c)}.`;
}

/** Accepted answers (newest first) and, separately, rejected tries with the reason. */
export default function AnswerList({ tries, challenge }: { tries: Try[]; challenge?: Challenge }) {
  const ok = tries.filter((t) => t.resp.result === "correct");
  const no = tries.filter((t) => t.resp.result !== "correct");
  if (!tries.length) return <p className="empty">No answers yet. {challenge?.choices?.length ? "Pick" : "Type"} a name above.</p>;
  return (
    <div className="stack">
      {ok.length > 0 && (
        <ol className="answers" aria-label="Accepted answers">
          {ok.map((t, i) => (
            <li key={i} className="ok"><Icon name="check" label="Correct" /><span>{t.label}{t.resp.value != null && ` (${t.resp.value.toLocaleString()})`}</span><span className="end">+{t.resp.points}</span></li>
          ))}
        </ol>
      )}
      {no.length > 0 && (
        <ul className="answers" aria-label="Tries that did not count">
          {no.map((t, i) => (
            <li key={i} className="no"><Icon name="x" label="Not counted" /><span>{t.label}</span><span className="end small r-reason">{reason(t.resp, challenge)}</span></li>
          ))}
        </ul>
      )}
    </div>
  );
}
