"use client";
import { useAct } from "@/lib/useAct";
import DifficultyPicker from "@/components/DifficultyPicker";
import { useCallback, useEffect, useState, useRef } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import ErrorPanel from "@/components/ErrorPanel";
import TableWrap from "@/components/TableWrap";
import SpinDraft from "@/components/dreamteam/SpinDraft";
import Face from "@/components/Face";
import Field from "@/components/dreamteam/Field";
import { useMeta } from "@/lib/useMeta";
import RewardSlot from "@/components/arcade/RewardSlot";
import Timer from "@/components/Timer";
import Wheel from "@/components/roulette/Wheel";
import { api, ApiError, type Lineup, type LineupResult, type LineupRow, type SlotName } from "@/lib/api";

const KEY = "nfl-trivia-session-dream_team";
const KINDS = [["all_time", "All-time"], ["team", "Random team"], ["theme", "Name theme"], ["decade", "Decade"], ["college", "College"], ["surprise", "Surprise me"]];
const NO_FIT = "No lineup can be built that way. Choose another rule.";

export default function DreamTeam() {
  const spins = !!useMeta()?.features?.includes("dreamspin");
  const [classic, setClassic] = useState(false);
  return (
    <>
      <h1>Dream Team</h1>
      {spins && (
        <div className="row" role="group" aria-label="Game style">
          <button type="button" className={classic ? "btn ghost" : "btn"} aria-pressed={!classic} onClick={() => setClassic(false)}>Spin draft</button>
          <button type="button" className={classic ? "btn" : "btn ghost"} aria-pressed={classic} onClick={() => setClassic(true)}>Classic</button>
        </div>
      )}
      {spins && !classic ? <SpinDraft /> : <Classic />}
    </>
  );
}

function Classic() {
  const [kind, setKind] = useState("all_time");
  const [theme, setTheme] = useState("");
  const [themes, setThemes] = useState<string[]>([]);
  const [timed, setTimed] = useState(false);
  const [game, setGame] = useState<Lineup | null>(null);
  const [offset, setOffset] = useState(0);
  const [slot, setSlot] = useState<SlotName>("QB");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [result, setResult] = useState<LineupResult | null>(null);
  const head = useRef<HTMLHeadingElement>(null);

  useEffect(() => { api.dreamOptions().then((o) => setThemes(o.themes), () => {}); }, []);
  useEffect(() => { if (result) head.current?.focus(); }, [result]);

  const { act, retry, error, busy } = useAct();

  const start = () => act(async () => {
    const stored = sessionStorage.getItem(KEY);
    const body = { constraint: kind, timed, ...(kind === "theme" && theme ? { theme } : {}) };
    const g = await api.dreamStart({ ...body, ...(stored ? { session_id: stored } : {}) }).catch((e) => {
      if (e instanceof ApiError && e.status === 404 && stored) return api.dreamStart(body);
      throw e;
    });
    sessionStorage.setItem(KEY, g.session_id);
    setOffset(Date.parse(g.server_now) - Date.now());
    setGame(g); setSlot("QB"); setNote(null); setResult(null);
  });

  const pick = (a: Answer) => game && act(async () => {
    const r = await api.dreamPick(game.challenge_id, slot, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    setGame({ ...game, picks: r.picks });
    setNote({ ok: r.ok, text: r.ok ? `${r.picks[slot]?.name} added at ${slot}.` : (r.reason ?? "Not allowed.") });
    const open = game.slots.find((s) => !r.picks[s.slot]);
    if (r.ok && open) setSlot(open.slot);
  });

  const finish = useCallback(() => {
    if (game) void act(async () => setResult(await api.dreamFinish(game.challenge_id)));
  }, [game]); // eslint-disable-line react-hooks/exhaustive-deps
  // the clock fires once, maybe during a pick (which act would swallow): score it as soon as that pick is back
  const late = useRef(false);
  useEffect(() => {
    if (!busy && late.current) { late.current = false; finish(); }
  }, [busy, finish]);

  const search = useCallback(
    (q: string, signal?: AbortSignal) => api.dreamSearch(game?.challenge_id ?? "", slot, q, signal),
    [game?.challenge_id, slot],
  );

  const filled = game ? Object.keys(game.picks).length : 0;
  const rows = (title: string, list: LineupRow[], share: boolean) => (
    <TableWrap label={title}><table>
      <caption>{title}</caption>
      <thead><tr><th scope="col">Slot</th><th scope="col">Player</th><th scope="col" className="n">Value</th>{share && <th scope="col" className="n">Of best</th>}</tr></thead>
      <tbody>{list.map((r) => <tr key={r.slot}><th scope="row">{r.slot}</th><td>{r.name ?? "Empty"}</td><td className="n">{r.value.toLocaleString()}</td>{share && <td className="n">{r.share}%</td>}</tr>)}</tbody>
    </table></TableWrap>
  );

  return (
    <>
      {error && <ErrorPanel error={error.detail === "no_valid_combination" || error.message.startsWith("No challenge") ? NO_FIT : error} onRetry={retry} />}
      {!game && (
        <form className="card dream" onSubmit={(e) => { e.preventDefault(); start(); }}>
          <p>Fill eight slots: QB, two WR, two RB, a FLEX, a TE and one defensive player. Your total is compared with the best lineup the rule allows.</p>
          <DifficultyPicker />
          <label className="stack">Rule
            <select value={kind} onChange={(e) => setKind(e.target.value)}>{KINDS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
          </label>
          {kind === "theme" && (
            <label className="stack">Theme
              <select value={theme} onChange={(e) => setTheme(e.target.value)}>
                <option value="">Spin for a theme</option>
                {themes.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </label>
          )}
          <label className="check"><input type="checkbox" checked={timed} onChange={(e) => setTimed(e.target.checked)} />Three-minute timer</label>
          <button type="submit" className="btn" disabled={busy}>Start building</button>
        </form>
      )}
      {game && (
        <div className="stack dream">
          <section className="card" aria-labelledby="rule-h">
            <h2 id="rule-h">{game.constraint.label}</h2>
            {game.constraint.type === "team" && <Wheel key={game.challenge_id} kind="team" value={game.constraint.value} onLanded={() => {}} />}
            <p className="muted small">Value is the career regular-season total through {game.constraint.cutoff}: PPR fantasy points for offense; for defense, tackle 1, sack 4, interception 5, forced fumble 3.</p>
            {game.ends_at && !result && <Timer startsAt={game.server_now} endsAt={game.ends_at} offsetMs={offset} onExpire={() => { if (busy) late.current = true; else finish(); }} />}
          </section>
          <Field picks={game.picks} on={result ? undefined : slot}
            onSlot={result ? undefined : (s) => { setSlot(s); setNote(null); setTimeout(() => document.querySelector<HTMLInputElement>(".combo input")?.focus(), 0); }} />
          {!result && (
            <>
              <fieldset className="slots">
                <legend>Lineup, {filled} of {game.slots.length}</legend>
                {game.slots.map((s) => (
                  <label key={s.slot} className={`slot ${slot === s.slot ? "on" : ""}`}>
                    <input type="radio" name="slot" checked={slot === s.slot} onChange={() => { setSlot(s.slot); setNote(null); }} />
                    <strong>{s.slot}</strong>
                    {game.picks[s.slot] && <Face url={game.picks[s.slot]!.picture} />}
                    <span>{game.picks[s.slot]?.name ?? "Empty"}</span>
                  </label>
                ))}
              </fieldset>
              <AnswerInput key={slot} label={`Player for ${slot}`} onSubmit={pick} busy={busy} search={search} min={3} />
              <p role="status" className={note ? (note.ok ? "ok" : "bad") : "muted"}>{note?.text ?? "Suggestions start at three letters."}</p>
              <div className="row">
                <button type="button" className="btn" onClick={finish} disabled={busy || filled < game.slots.length}>Score my lineup</button>
                <button type="button" className="btn ghost" onClick={finish} disabled={busy}>Give up</button>
              </div>
            </>
          )}
          {result && (
            <section className="card over stack" aria-labelledby="res-h">
              <h2 id="res-h" ref={head} tabIndex={-1}>{result.percent}% of the best lineup</h2>
              <RewardSlot id={game.challenge_id} />
              <DifficultyPicker />
              <div className="row"><button type="button" className="btn" data-next onClick={() => { setGame(null); setResult(null); }}>Play again</button></div>
              {rows("Your lineup", result.lineup, true)}
              {rows("Best possible lineup", result.optimal, false)}
            </section>
          )}
        </div>
      )}
    </>
  );
}
