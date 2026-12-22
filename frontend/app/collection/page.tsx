"use client";
import { useEffect, useState } from "react";
import UltimateCard from "@/components/card/UltimateCard";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import { api, ApiError, type Collection, type UCard } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";

const SERIES = ["Base", "Peak Season", "Legend", "Special"];
const RARITIES = ["Common", "Uncommon", "Rare", "Elite", "Iconic"];

export default function CollectionPage() {
  const features = useMeta()?.features;
  const [book, setBook] = useState<Collection | null>(null);
  const [total, setTotal] = useState(0);
  const [open, setOpen] = useState<UCard | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [f, setF] = useState({ pos: "", rarity: "", series: "", name: "", min: "" });
  const load = () => {
    void api.collection().then((b) => { setBook(b); setError(null); }, (e: ApiError) => setError(e));
    void api.ultimateCards().then((l) => setTotal(l.length), () => {});
  };
  useEffect(load, []);

  if (features && !features.includes("ultimate")) return <><h1>Collection</h1><p>Ultimate Team is not switched on yet.</p></>;
  if (!book) return <><h1>Collection</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</>;
  const positions = [...new Set(book.cards.map((c) => c.position))].sort();
  const shown = book.cards.filter((c) =>
    (!f.pos || c.position === f.pos) && (!f.rarity || c.rarity === f.rarity) && (!f.series || c.series === f.series) &&
    (!f.name || c.display_name.toLowerCase().includes(f.name.toLowerCase())) && (!f.min || c.rating >= Number(f.min)));
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <>
      <h1>Collection: {book.unique} of {total || "…"} cards</h1>
      <p>{book.copies - book.unique} duplicate {book.copies - book.unique === 1 ? "copy" : "copies"}. Series: {SERIES.map((s) => `${s} ${book.cards.filter((c) => c.series === s).length}`).join(", ")}.</p>
      {open && <div className="ucard-stage"><UltimateCard card={open} key={open.card_id} /></div>}
      <div className="filters">
        <label>Name <input value={f.name} onChange={set("name")} /></label>
        <label>Position <select value={f.pos} onChange={set("pos")}><option value="">All</option>{positions.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Rarity <select value={f.rarity} onChange={set("rarity")}><option value="">All</option>{RARITIES.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Series <select value={f.series} onChange={set("series")}><option value="">All</option>{SERIES.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Rating at least <input type="number" min={0} max={99} value={f.min} onChange={set("min")} /></label>
      </div>
      <p role="status">{shown.length} shown</p>
      <ul className="utiles">
        {shown.map((c) => (
          <li key={c.card_id}>
            <button type="button" className="utile" onClick={() => api.ultimateCard(c.card_id).then(setOpen, (e: ApiError) => setError(e))}>
              <b>{c.rating}</b> {c.display_name} <span className="small">{c.position}, {c.rarity}, {c.series}{c.quantity > 1 ? `, x${c.quantity}` : ""}</span>
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
