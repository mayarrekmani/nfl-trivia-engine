"use client";
import { useState } from "react";
import type { Mode, RoundType, Settings } from "@/lib/api";

// Career Detective, Dream Team and the Grid have their own setup forms
type SetupMode = Exclude<Mode, "career_detective" | "dream_team" | "grid" | "daily" | "endless" | "grid_cell" | "connections" | "milestone">;
import { useMeta } from "@/lib/useMeta";
import { useLevel } from "@/lib/useLevel";

// What each mode lets the player choose.
const fields: Record<SetupMode, { round: RoundType[]; postseason: boolean; range: boolean; status: boolean; team: boolean }> = {
  player_identification: { round: ["single", "timed"], postseason: false, range: false, status: true, team: false },
  statistical_roulette: { round: ["single", "unlimited", "timed"], postseason: true, range: true, status: false, team: true },
  random_generator: { round: ["single", "unlimited", "timed"], postseason: true, range: true, status: false, team: false },
};
const roundLabel: Record<RoundType, string> = { single: "One answer", unlimited: "Unlimited answers", timed: "Timed" };

/** Settings form; shows only what applies to `mode`. onSubmit gets a partial Settings (mode included). */
export default function SetupForm({ mode, initial, busy, submitLabel = "Start round", onSubmit }: {
  mode: SetupMode; initial?: Partial<Settings> | null; busy?: boolean; submitLabel?: string; onSubmit: (s: Partial<Settings> & { mode: SetupMode }) => void;
}) {
  const meta = useMeta();
  const f = fields[mode];
  const [difficulty, setDifficulty] = useLevel<Settings["difficulty"]>(initial?.difficulty ?? "medium", initial?.difficulty === "expert" || initial?.difficulty === "random"); // one global setting; expert and random are this session's own
  const [round, setRound] = useState<RoundType>(initial?.round_type && f.round.includes(initial.round_type) ? initial.round_type : "single");
  const [limit, setLimit] = useState(initial?.time_limit_seconds ?? 60);
  const [post, setPost] = useState(initial?.include_postseason ?? false);
  const [from, setFrom] = useState<number | null>(initial?.season_range?.[0] ?? null);
  const [to, setTo] = useState<number | null>(initial?.season_range?.[1] ?? null);
  const [status, setStatus] = useState(initial?.player_status ?? "any");
  const [team, setTeam] = useState(initial?.randomize_team ?? true);
  const [progressive, setProgressive] = useState(initial?.progressive ?? false);
  const canReveal = mode === "player_identification" && (meta?.features ?? []).includes("progressive");
  const seasons = meta?.seasons ?? [];
  const start = from ?? seasons[0] ?? 1999, end = to ?? meta?.default_cutoff ?? 2025;
  const limitOk = limit >= 15 && limit <= 300;
  const rangeOk = start <= end;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!limitOk || !rangeOk) return;
    onSubmit({
      mode, difficulty, round_type: round,
      ...(round === "timed" ? { time_limit_seconds: limit } : {}),
      ...(f.postseason ? { include_postseason: post } : {}),
      // until the season list loads, the shown years are placeholders: let the server use its default range
      ...(f.range && (meta || from != null) ? { season_range: [start, end] as [number, number] } : {}),
      ...(canReveal ? { progressive } : {}),
      ...(f.status ? { player_status: status } : {}),
      ...(f.team ? { randomize_team: team } : {}),
    });
  };
  const years = (v: number, set: (n: number) => void, label: string) => (
    <div className="field"><label htmlFor={`sr-${label}`}>{label}</label>
      <select id={`sr-${label}`} value={v} onChange={(e) => set(Number(e.target.value))}>
        {(seasons.length ? seasons : [v]).map((s) => <option key={s}>{s}</option>)}
      </select></div>
  );

  return (
    <form className="card" onSubmit={submit} aria-busy={busy}>
      <div className="fields">
        <div className="field"><label htmlFor="difficulty">Difficulty</label>
          <select id="difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value as Settings["difficulty"])}>
            {(meta?.difficulties ?? ["easy", "medium", "hard", "expert", "random"]).map((d) => <option key={d} value={d}>{d[0].toUpperCase() + d.slice(1)}</option>)}
          </select></div>
        {f.status && (
          <div className="field"><label htmlFor="status">Players</label>
            <select id="status" value={status} onChange={(e) => setStatus(e.target.value as Settings["player_status"])}>
              <option value="any">Active and retired</option><option value="active">Active only</option><option value="retired">Retired only</option>
            </select></div>
        )}
      </div>
      <fieldset>
        <legend>Round type</legend>
        <div className="radios">
          {f.round.map((r) => <label key={r}><input type="radio" name="round" checked={round === r} onChange={() => setRound(r)} />{roundLabel[r]}</label>)}
        </div>
      </fieldset>
      {round === "timed" && (
        <div className="field"><label htmlFor="limit">Time limit in seconds</label>
          <input id="limit" type="number" inputMode="numeric" min={15} max={300} value={limit} aria-invalid={!limitOk} aria-describedby="limit-h"
            onChange={(e) => setLimit(Number(e.target.value))} />
          <span id="limit-h" className="small">{limitOk ? "From 15 to 300." : "Enter a number from 15 to 300."}</span></div>
      )}
      {f.range && (
        <div className="fields">{years(start, setFrom, "From season")}{years(end, setTo, "To season")}
          {!rangeOk && <p role="alert" className="small" style={{ color: "var(--bad)" }}>The first season must not be after the last.</p>}</div>
      )}
      {canReveal && <label className="check"><input type="checkbox" checked={progressive} onChange={(e) => setProgressive(e.target.checked)} />Sharpen the photo with each wrong guess</label>}
      {f.postseason && <label className="check"><input type="checkbox" checked={post} onChange={(e) => setPost(e.target.checked)} />Include postseason</label>}
      {f.team && <label className="check"><input type="checkbox" checked={team} onChange={(e) => setTeam(e.target.checked)} />Add a team constraint</label>}
      <div><button type="submit" className="btn" disabled={busy || !limitOk || !rangeOk}>{submitLabel}</button></div>
    </form>
  );
}
