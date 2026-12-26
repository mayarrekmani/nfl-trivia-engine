"use client";
import { useAct } from "@/lib/useAct";
import DifficultyPicker from "@/components/DifficultyPicker";
import { useCallback, useEffect, useState, useRef } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import ErrorPanel from "@/components/ErrorPanel";
import TableWrap from "@/components/TableWrap";
import RewardSlot from "@/components/arcade/RewardSlot";
import PrizeWheel from "@/components/PrizeWheel";
import Face from "@/components/Face";
import Field from "./Field";
import { api, ApiError, type LineupResult, type LineupRow, type SlotName, type Spin, type SpinPick } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { cue } from "@/lib/sound";

const OPEN = "huddle-draft"; // the draft on the table, for a reload
const ROLE: Record<string, string> = { QB: "Quarterback", RB: "Running back", WR: "Receiver", TE: "Tight end", FLEX: "Flex", DEF: "Defender" };
const PACKS = [["team", "Teams"], ["college", "Colleges"], ["letter", "Letters"], ["decade", "Decades"], ["theme", "Names"], ["mixed", "Mixed"]];
export default function SpinDraft() {
  const [pack, setPack] = useState("team");
  const [game, setGame] = useState<Spin | null>(null);
  const [slot, setSlot] = useState<SlotName>("QB");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [result, setResult] = useState<LineupResult | null>(null);
  const [copied, setCopied] = useState(false);
  const [shown, setShown] = useState(""); // the spin the wheel has finished showing
  const [auto, setAuto] = useState(false); // a re-spin turns by itself
  const [double, setDouble] = useState(false);
  const [slotShown, setSlotShown] = useState(""); // the same for the position wheel
  const [pressed, setPressed] = useState(""); // double spin: the spin both wheels were started for
  const head = useRef<HTMLHeadingElement>(null);
  useEffect(() => { if (result) head.current?.focus(); }, [result]);

  const { act, retry, error, busy } = useAct();
  const start = (daily: boolean) => act(async () => {
    setShown(""); setSlotShown(""); setAuto(false);
    const next = await api.spinStart({ pack, daily, double });
    sessionStorage.setItem(OPEN, next.challenge_id);
    setGame(next);
    setSlot(next.slot ?? "QB"); setNote(null); setResult(null); setCopied(false);
  });
  const finish = () => game && act(async () => { setResult(await api.dreamFinish(game.challenge_id)); sessionStorage.removeItem(OPEN); });
  // the draft as the server has it: after a reload, and instead of resending a pick or a re-spin
  const load = async (id: string) => {
    const g = await api.spinState(id).catch((e) => { if (e instanceof ApiError && (e.status === 404 || e.status === 409)) return null; throw e; });
    if (!g) return sessionStorage.removeItem(OPEN);
    setAuto(false); setNote(null); setGame(g); setSlot(g.slot ?? g.slots.find((s) => !g.picks[s.slot])?.slot ?? "QB");
  };
  useEffect(() => {
    const id = sessionStorage.getItem(OPEN);
    if (id) void act(() => load(id));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const pick = (a: Answer) => game && act(async () => {
    const r: SpinPick = await api.spinPick(game.challenge_id, slot, a.player_id ? { player_id: a.player_id } : { answer: a.answer });
    if (r.ok) setAuto(false);
    setGame(r);
    setNote({ ok: r.ok, text: r.ok ? `${r.picks[slot]?.name} at ${slot}: ${r.value?.toLocaleString()} points, ${r.share}% of the best there.` : (r.reason ?? "Not allowed.") });
    const open = r.slot ?? r.slots.find((s) => !r.picks[s.slot])?.slot;
    if (r.ok && open) setSlot(open);
  }, () => load(game.challenge_id));
  const respin = () => game && act(async () => { const next = await api.respin(game.challenge_id); setAuto(true); setGame(next); setSlot(next.slot ?? slot); setNote(null); }, () => load(game.challenge_id));
  const search = useCallback(
    (q: string, signal?: AbortSignal) => api.dreamSearch(game?.challenge_id ?? "", slot, q, signal),
    [game?.challenge_id, slot],
  );

  const filled = game ? Object.keys(game.picks).length : 0;
  const spinId = game ? `${game.challenge_id}:${filled}:${game.respins}` : "";
  const open = !!game?.constraint && shown === spinId && (!game.slot_wheel || slotShown === spinId);
  const together = auto || pressed === spinId;
  useEffect(() => { if (open && game?.slot_wheel) cue("reveal"); }, [open]); // eslint-disable-line react-hooks/exhaustive-deps -- one sound and buzz for the pair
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
      {error && <ErrorPanel error={error} onRetry={retry} />}
      {!game && (
        <form className="card" onSubmit={(e) => { e.preventDefault(); void start(false); }}>
          <p>Eight picks. Before each one the wheel spins, and your player must fit where it lands. Choose which slot to fill. You have two re-spins.</p>
          <label className="stack">Wheel pack
            <select value={pack} onChange={(e) => setPack(e.target.value)}>{PACKS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
          </label>
          <label className="check"><input type="checkbox" checked={double} onChange={(e) => setDouble(e.target.checked)} />Double spin: a second wheel picks the position (not in today&apos;s draft)</label>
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
              <h2 id="spin-h" key={open ? game.constraint.label : "spin"}>Pick {filled + 1}: {open ? `${game.slot ? `${game.slot}, ` : ""}${game.constraint.label}` : game.slot_wheel ? "spin both wheels" : "spin the wheel"}</h2>
              {game.slot_wheel && !together && !open && <div><button type="button" className="btn spin-btn" autoFocus onClick={() => setPressed(spinId)}>Spin both wheels</button></div>}
              <div className={game.slot_wheel ? "wheels duo" : undefined}>
                {/* the position wheel lands last, so the pair reads as one result */}
                {game.slot_wheel && <div><h3>Position</h3><PrizeWheel key={`slot-${spinId}`} wedges={game.slot_wheel.wedges} landed={game.slot_wheel.landed} go={together} extra={300} quiet onLanded={() => setSlotShown(spinId)} /></div>}
                {game.wheel && (game.slot_wheel
                  ? <div><h3>Rule</h3><PrizeWheel key={spinId} wedges={game.wheel.wedges} landed={game.wheel.landed} go={together} onLanded={() => setShown(spinId)} /></div>
                  : <PrizeWheel key={spinId} wedges={game.wheel.wedges} landed={game.wheel.landed} auto={auto} onLanded={() => setShown(spinId)} />)}
              </div>
              {game.slot && open && <p className="pair-banner" role="status">{ROLE[game.slot.replace(/\d/, "")]} + {game.constraint.label.replace(/^Played for (the )?/, "")}</p>}
              <div className="row">
                <button type="button" className="btn ghost" onClick={respin} disabled={busy || !open || !game.respins}>Re-spin ({game.respins} left)</button>
              </div>
            </section>
          ) : <p>All eight slots are filled.</p>}
          <Field picks={game.picks} on={game.constraint && (!game.slot || open) ? slot : undefined}
            onSlot={game.constraint && !game.double ? (s) => { setSlot(s); setNote(null); setTimeout(() => document.querySelector<HTMLInputElement>(".combo input")?.focus(), 0); } : undefined} />
          {game.constraint && (
            <>
              <fieldset className="slots">
                <legend>Lineup, {filled} of 8</legend>
                {game.slots.map((s) => (
                  <label key={s.slot} className={`slot ${slot === s.slot && (!game.double || open) ? "on" : ""}`}>
                    <input type="radio" name="slot" checked={slot === s.slot && (!game.double || open)} disabled={!!game.picks[s.slot] || (game.double && (!open || s.slot !== game.slot))} onChange={() => { setSlot(s.slot); setNote(null); }} />
                    <strong>{s.slot}</strong>
                    {game.picks[s.slot] && <Face url={game.picks[s.slot]!.picture} />}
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
          <p className="muted small">The best lineup takes one player from each of your spins, {game.double ? "each in the slot its spin was for" : "in the slots that add up highest"}.</p>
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
