"use client";
import { useEffect, useState } from "react";
import UltimateCard from "@/components/card/UltimateCard";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import { api, ApiError, type UCard, type UCardSummary } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";

export default function Ultimate() {
  const features = useMeta()?.features;
  const [list, setList] = useState<UCardSummary[] | null>(null);
  const [open, setOpen] = useState<UCard | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [pos, setPos] = useState("");
  const load = () => api.ultimateCards().then((l) => { setList(l); setError(null); }, (e: ApiError) => setError(e));
  useEffect(() => { void load(); }, []);

  if (features && !features.includes("ultimate")) return <><h1>Ultimate Team</h1><p>Ultimate Team is not switched on yet.</p></>;
  if (!list) return <><h1>Ultimate Team</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</>;
  const positions = [...new Set(list.map((c) => c.position))].sort();
  const shown = list.filter((c) => !pos || c.position === pos);
  return (
    <>
      <h1>Ultimate Team: {list.length} cards</h1>
      <p>Every card is rated by one published formula from real stats. Pick a card, then turn it over.</p>
      {open && <div className="ucard-stage"><UltimateCard card={open} key={open.card_id} /></div>}
      <label>Position <select value={pos} onChange={(e) => setPos(e.target.value)}>
        <option value="">All</option>{positions.map((p) => <option key={p}>{p}</option>)}
      </select></label>
      <ul className="utiles">
        {shown.map((c) => (
          <li key={c.card_id}>
            <button type="button" className="utile" onClick={() => api.ultimateCard(c.card_id).then(setOpen, (e: ApiError) => setError(e))}>
              <b>{c.rating}</b> {c.display_name} <span className="small">{c.position}, {c.rarity}, {c.series}</span>
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
