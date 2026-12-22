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
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const [f, setF] = useState({ pos: "", rarity: "", series: "", name: "", min: "" });
  const load = () => {
    void api.collection().then((b) => { setBook(b); setError(null); }, (e: ApiError) => setError(e));
    void api.ultimateCards().then((l) => setTotal(l.length), () => {});
  };
  useEffect(load, []);

  if (features && !features.includes("ultimate")) return <><h1>Collection</h1><p>Ultimate Team is not switched on yet.</p></>;
  if (!book) return <><h1>Collection</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</>;
  const positions = [...new Set(book.cards.map((c) => c.group ?? c.position))].sort();
  const shown = book.cards.filter((c) =>
    (!f.pos || (c.group ?? c.position) === f.pos) && (!f.rarity || c.rarity === f.rarity) && (!f.series || c.series === f.series) &&
    (!f.name || c.display_name.toLowerCase().includes(f.name.toLowerCase())) && (!f.min || c.shown >= Number(f.min)));
  const mine = open && book.cards.find((c) => c.card_id === open.card_id);
  const act = (p: Promise<unknown>, said: string) => p.then(() => { setNote(said); load(); }, (e: ApiError) => setNote(e.message));
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <>
      <h1>Collection: {book.unique} of {total || "…"} cards</h1>
      <p>{book.copies - book.unique} duplicate {book.copies - book.unique === 1 ? "copy" : "copies"}. Series: {SERIES.map((s) => `${s} ${book.cards.filter((c) => c.series === s).length}`).join(", ")}.</p>
      {features?.includes("packs") && <p>Coins: <b>{book.coins}</b>. Training points: <b>{book.training}</b>. Rounds pay up to {book.cap} coins a day; {book.left} left today.</p>}
      {open && <div className="ucard-stage"><UltimateCard card={open} key={open.card_id} used={mine?.used} /></div>}
      {mine && (
        <section aria-label="Upgrade this card">
          <p>Used {mine.used} {mine.used === 1 ? "time" : "times"} for a card bonus.</p>
          <p>Level {mine.level} of {book.costs.points.length}. Shown rating {mine.shown} (rated {mine.rating} by the formula, which never changes).</p>
          {mine.level < book.costs.points.length && (
            <button type="button" className="btn" disabled={book.training < book.costs.points[mine.level] || book.coins < book.costs.coins[mine.level]}
              onClick={() => act(api.upgradeCard(mine.card_id, mine.level + 1), "Upgraded.")}>
              Upgrade to level {mine.level + 1}: rating {mine.shown} to {Math.min(99, mine.shown + 1)}, costs {book.costs.points[mine.level]} points and {book.costs.coins[mine.level]} coins
            </button>
          )}
          {mine.level < book.costs.points.length && (book.training < book.costs.points[mine.level] || book.coins < book.costs.coins[mine.level]) && (
            <p className="small">To upgrade you need {book.costs.points[mine.level]} training points (you have {book.training}) and {book.costs.coins[mine.level]} coins (you have {book.coins}). Duplicate cards turn into training points.</p>
          )}
          <p className="small muted">A card can be upgraded {book.costs.points.length} times, to a shown rating of 99 at most.</p>
          {mine.quantity > 1 && (
            <button type="button" className="btn" onClick={() => act(api.convertCard(mine.card_id), "Duplicates converted.")}>
              Convert {mine.quantity - 1} duplicate {mine.quantity === 2 ? "copy" : "copies"} into {(mine.quantity - 1) * (book.costs.per_duplicate[mine.rarity] ?? 0)} training points
            </button>
          )}
          {note && <p role="status">{note}</p>}
        </section>
      )}
      <div className="filters">
        <label>Name <input value={f.name} onChange={set("name")} /></label>
        <label>Position <select value={f.pos} onChange={set("pos")}><option value="">All</option>{positions.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Rarity <select value={f.rarity} onChange={set("rarity")}><option value="">All</option>{RARITIES.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Series <select value={f.series} onChange={set("series")}><option value="">All</option>{SERIES.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Rating at least <input type="number" min={0} max={99} value={f.min} onChange={set("min")} /></label>
      </div>
      <p role="status">{shown.length} shown</p>
      {book.cards.length === 0 && <p>No cards yet. <a href="/packs">Open your free Starter pack</a> on the Packs page.</p>}
      <ul className="utiles">
        {shown.map((c) => (
          <li key={c.card_id}>
            <button type="button" className="utile" onClick={() => api.ultimateCard(c.card_id).then(setOpen, (e: ApiError) => setError(e))}>
              <b>{c.shown}</b> {c.display_name} <span className="small">{c.position}, {c.rarity}, {c.series}{c.level ? `, level ${c.level}` : ""}{c.quantity > 1 ? `, x${c.quantity}` : ""}{c.used ? `, used ${c.used}x` : ""}</span>
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
