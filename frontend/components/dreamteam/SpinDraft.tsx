"use client";
import DifficultyPicker from "@/components/DifficultyPicker";
import { useCallback, useEffect, useRef, useState } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import ErrorPanel from "@/components/ErrorPanel";
import TableWrap from "@/components/TableWrap";
import RewardSlot from "@/components/arcade/RewardSlot";
import PrizeWheel from "@/components/PrizeWheel";
import { api, ApiError, type LineupResult, type LineupRow, type SlotName, type Spin, type SpinPick } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";

const PACKS = [["team", "Teams"], ["college", "Colleges"], ["letter", "Letters"], ["decade", "Decades"], ["theme", "Names"], ["mixed", "Mixed"]];
const SPOTS: Record<SlotName, [number, number]> = { // where each slot lines up on the field
  WR1: [30, 92], TE: [95, 92], QB: [160, 122], WR2: [290, 92], RB1: [120, 150], RB2: [200, 150], FLEX: [240, 118], DEF: [160, 38],
};

function Field({ picks, on }: { picks: Spin["picks"]; on?: SlotName }) {
  return (
    <svg className="field-art" viewBox="0 0 320 172" role="img" aria-label={`Lineup board: ${Object.keys(picks).length} of 8 filled`}>
      <rect width="320" height="172" rx="4" className="turf" />
      {[20, 56, 110, 145].map((y) => <line key={y} x1="8" x2="312" y1={y} y2={y} className="yardline" />)}
      <line x1="8" x2="312" y1="70" y2="70" className="scrimmage" />
      {(Object.keys(SPOTS) as SlotName[]).map((slot) => {
        const [x, y] = SPOTS[slot], p = picks[slot];
        return (
          <g key={slot} className={`spot ${p ? "full" : ""} ${on === slot ? "on" : ""}`}>
            <circle cx={x} cy={y} r="13" />
            <text x={x} y={y + 3}>{slot.replace(/\d/, "")}</text>
            {p && <text x={x} y={y + 22} className="who">{p.name.split(" ").slice(1).join(" ") || p.name}</text>}
          </g>
        );
      })}
    </svg>
  );
}

export default function SpinDraft() {
  const [pack, setPack] = useState("team");
  const [game, setGame] = useState<Spin | null>(null);
  const [slot, setSlot] = useState<SlotName>("QB");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [result, setResult] = useState<LineupResult | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [shown, setShown] = useState(""); // the spin the wheel has finished showing
  const [auto, setAuto] = useState(false); // a re-spin turns by itself
  const head = useRef<HTMLHeadingElement>(null);
  useEffect(() => { if (result) head.current?.focus(); }, [result]);

  const act = async (fn: () => Promise<void>) => {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry.")); }
    finally { setBusy(false); }
  };
  const start = (daily: boolean) => act(async () => {
    setShown(""); setAuto(false);
    setGame(await api.spinStart({ pack, daily }));
    setSlot("QB"); setNote(null); setResult(null); setCopied(false);
  });
  const finish = () => game && act(async () => setResult(await api.dreamFinish(game.challenge_id)));
  const pick = (a: Answer) => game && act(async () => {
    const r: SpinPick = await api.spinPick(game.challenge_id, slot, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    if (r.ok) setAuto(false);
    setGame(r);
    setNote({ ok: r.ok, text: r.ok ? `${r.picks[slot]?.name} at ${slot}: ${r.value?.toLocaleString()} points, ${r.share}% of the best there.` : (r.reason ?? "Not allowed.") });
    const open = r.slots.find((s) => !r.picks[s.slot]);
    if (r.ok && open) setSlot(open.slot);
  });
  const respin = () => game && act(async () => { const next = await api.respin(game.challenge_id); setAuto(true); setGame(next); setNote(null); });
  const search = useCallback(
    (q: string, signal?: AbortSignal) => api.dreamSearch(game?.challenge_id ?? "", slot, q, signal),
    [game?.challenge_id, slot],
  );

  const filled = game ? Object.keys(game.picks).length : 0;
  const spinId = game ? `${game.challenge_id}:${filled}:${game.respins}` : "";
  const open = !!game?.constraint && shown === spinId;
  const rows = (title: string, list: LineupRow[]) => (
    <TableWrap label={title}><table>
      <caption>{title}</caption>
      <thead><tr><th scope="col">Slot</th><th scope="col">Player</th><th scope="col" className="n">Value</th></tr></thead>
      <tbody>{list.map((r) => <tr key={r.slot}><th scope="row">{r.slot}</th><td>{r.name ?? "Empty"}</td><td className="n">{r.value.toLocaleString()}</td></tr>)}</tbody>
    </table></TableWrap>
  );
  const share = () => {
    if (!result) return;
    const text = `${APP_NAME} spin draft${game?.daily ? " (today's)" : ""}: ${result.grade}, ${result.percent}% of the best lineup. ${window.location.origin}/dreamteam`;
    navigator.clipboard?.writeText(text).then(() => setCopied(true), () => {});
  };

  return (
    <div className="stack dream draft">
      {error && <ErrorPanel error={error} />}
      {!game && (
        <form className="card" onSubmit={(e) => { e.preventDefault(); void start(false); }}>
          <p>Eight picks. Before each one the wheel spins, and your player must fit where it lands. Choose which slot to fill. You have two re-spins.</p>
          <label className="stack">Wheel pack
            <select value={pack} onChange={(e) => setPack(e.target.value)}>{PACKS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
          </label>
          <DifficultyPicker />
          <div className="row">
            <button type="submit" className="btn" disabled={busy}>Start the draft</button>
            <button type="button" className="btn ghost" disabled={busy} onClick={() => void start(true)}>Today&apos;s draft</button>
          </div>
        </form>
      )}
      {game && !result && (
        <>
          {game.constraint ? (
            <section className="card spin-card" aria-labelledby="spin-h">
              <h2 id="spin-h" key={open ? game.constraint.label : "spin"}>Pick {filled + 1}: {open ? game.constraint.label : "spin the wheel"}</h2>
              {game.wheel && <PrizeWheel key={spinId} wedges={game.wheel.wedges} landed={game.wheel.landed} auto={auto} onLanded={() => setShown(spinId)} />}
              <div className="row">
                <button type="button" className="btn ghost" onClick={respin} disabled={busy || !open || !game.respins}>Re-spin ({game.respins} left)</button>
              </div>
            </section>
          ) : <p>All eight slots are filled.</p>}
          <Field picks={game.picks} on={game.constraint ? slot : undefined} />
          {game.constraint && (
            <>
              <fieldset className="slots">
                <legend>Lineup, {filled} of 8</legend>
                {game.slots.map((s) => (
                  <label key={s.slot} className={`slot ${slot === s.slot ? "on" : ""}`}>
                    <input type="radio" name="slot" checked={slot === s.slot} disabled={!!game.picks[s.slot]} onChange={() => { setSlot(s.slot); setNote(null); }} />
                    <strong>{s.slot}</strong>
                    <span>{game.picks[s.slot]?.name ?? "Empty"}</span>
                  </label>
                ))}
              </fieldset>
              {open && <AnswerInput key={`${slot}-${filled}`} label={`Player for ${slot}`} onSubmit={pick} busy={busy} search={search} min={3} />}
            </>
          )}
          <p role="status" className={note ? (note.ok ? "ok" : "bad") : "muted"}>{note?.text ?? "Suggestions start at three letters."}</p>
          <div className="row">
            {!game.constraint && <button type="button" className="btn" data-next onClick={finish} disabled={busy}>Grade my draft</button>}
            {game.constraint && <button type="button" className="btn ghost" onClick={finish} disabled={busy}>Give up</button>}
          </div>
        </>
      )}
      {game && result && (
        <section className="card over stack" aria-labelledby="res-h">
          <h2 id="res-h" ref={head} tabIndex={-1}>Grade {result.grade}: {result.percent}% of the best lineup</h2>
          <p className="muted small">The best lineup takes one player from each of your spins, in the slots that add up highest.</p>
          <RewardSlot id={game.challenge_id} />
          <DifficultyPicker />
          <div className="row">
            <button type="button" className="btn" data-next onClick={() => { setGame(null); setResult(null); }}>Play again</button>
            <button type="button" className="btn ghost" onClick={share}>{copied ? "Copied" : "Copy result"}</button>
          </div>
          <Field picks={game.picks} />
          {rows("Your lineup", result.lineup)}
          {rows("Best possible lineup", result.optimal)}
        </section>
      )}
    </div>
  );
}
