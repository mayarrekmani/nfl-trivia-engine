"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import { api, ApiError, type Collection, type Squad } from "@/lib/api";
import { squadImage } from "@/lib/squadImage";
import { useMeta } from "@/lib/useMeta";

export default function SquadPage() {
  const features = useMeta()?.features;
  const [squad, setSquad] = useState<Squad | null>(null);
  const [book, setBook] = useState<Collection | null>(null);
  const [pick, setPick] = useState<Record<string, string>>({});
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const fill = (s: Squad) => { setSquad(s); setPick(Object.fromEntries(s.slots.map((x) => [x.slot, x.card?.card_id ?? ""]))); };
  const load = () => {
    void api.collection().then(setBook, (e: ApiError) => setError(e));
    void api.squad().then(fill, (e: ApiError) => setError(e));
  };
  useEffect(load, []);

  if (features && !features.includes("squad")) return <><h1>Squad</h1><p>Squads are not switched on yet.</p></>;
  if (!squad || !book) return <><h1>Squad</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</>;

  const taken = new Set(Object.values(pick).filter(Boolean));
  // live while cards are swapped; the saved number is the server's own
  const changed = squad.slots.some((s) => (pick[s.slot] ?? "") !== (s.card?.card_id ?? ""));
  const overall = !changed ? squad.overall : Math.round(10 * squad.slots.reduce((sum, s) =>
    sum + (squad.weights[s.slot] ?? 0) * (book.cards.find((c) => c.card_id === pick[s.slot])?.shown ?? 0), 0)) / 10;
  const save = () => api.saveSquad(Object.fromEntries(Object.entries(pick).map(([k, v]) => [k, v || null]))).then((s) => { fill(s); setNote("Saved."); }, (e: ApiError) => setNote(e.message));
  const fromDream = () => api.squadFromDreamTeam().then((p) => { setPick(Object.fromEntries(Object.entries(p).map(([k, v]) => [k, v ?? ""]))); setNote("Loaded from your best Dream Team. Save to keep it."); }, (e: ApiError) => setNote(e.message));
  const share = async () => {
    const blob = await squadImage(squad);
    if (!blob) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "my-squad.png"; a.click();
    URL.revokeObjectURL(a.href);
  };
  const powerOf = (slot: string) => (squad.weights[slot] ?? 0) * (book.cards.find((c) => c.card_id === pick[slot])?.shown ?? 0);
  const empty = squad.slots.filter((s) => !pick[s.slot]).length;
  const autoFill = () => api.autoSquad().then((s) => { fill(s); setNote("Your best cards are in and saved."); }, (e: ApiError) => setNote(e.message));
  return (
    <>
      <h1>Squad: {overall} overall</h1>
      {changed && <p className="small muted">Not saved yet.</p>}
      {empty > 0 && <p><strong>Warning:</strong> {empty} empty {empty === 1 ? "slot counts" : "slots count"} as 0 power.</p>}
      <p className="row"><button type="button" className="btn" onClick={() => void autoFill()}>Auto-fill my best squad</button> <Link href="/packs">Packs</Link> <Link href="/collection">Collection</Link></p>
      <p>Team power is the overall. Eight slots from the cards you own. The overall weights each slot: QB 22%, DEF 14%, each WR and RB 12%, TE and FLEX 8%. Upgraded cards count at their shown rating.</p>
      <ul className="utiles">
        {squad.slots.map((s) => (
          <li key={s.slot} className="utile">
            <label>{s.slot} ({s.accepts.join(", ")})
              <select value={pick[s.slot] ?? ""} onChange={(e) => setPick({ ...pick, [s.slot]: e.target.value })}>
                <option value="">Empty</option>
                {book.cards.filter((c) => s.accepts.includes(c.group ?? "") && (!taken.has(c.card_id) || pick[s.slot] === c.card_id))
                  .map((c) => <option key={c.card_id} value={c.card_id}>{c.shown} {c.display_name} ({c.position})</option>)}
              </select>
            </label>
            <span className="small num">Adds {powerOf(s.slot).toFixed(1)} team power ({Math.round(100 * (squad.weights[s.slot] ?? 0))}% weight)</span>
          </li>
        ))}
      </ul>
      <p>
        <button type="button" className="btn" onClick={() => void save()}>Save squad</button>{" "}
        <button type="button" className="btn" onClick={() => void fromDream()}>Start from my best Dream Team</button>{" "}
        <button type="button" className="btn" onClick={() => void share()}>Download squad image</button>
      </p>
      {note && <p role="status">{note}</p>}
    </>
  );
}
