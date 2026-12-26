"use client";
import { useEffect, useRef, useState } from "react";
import Album, { Slot } from "@/components/album/Album";
import UltimateCard from "@/components/card/UltimateCard";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import { api, ApiError, type Collection, type UCard } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import ButtonLink from "@/components/ButtonLink";
import External from "@/components/External";

const SERIES = ["Base", "Peak Season", "Legend", "Special"];
const RARITIES = ["Common", "Uncommon", "Rare", "Elite", "Iconic"];
const SEEN = "nfl-trivia-seen-cards"; // cards already looked at; the rest carry a NEW ribbon

function seen(): string[] {
  try { return JSON.parse(localStorage.getItem(SEEN) ?? "[]") as string[]; } catch { return []; }
}

export default function CollectionPage() {
  const features = useMeta()?.features;
  const [book, setBook] = useState<Collection | null>(null);
  const [total, setTotal] = useState(0);
  const [open, setOpen] = useState<UCard | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const [f, setF] = useState({ pos: "", rarity: "", series: "", name: "", min: "", show: "", team: "", sort: "" });
  const [viewed, setViewed] = useState<string[] | null>(null);
  const [cheer, setCheer] = useState<string[]>([]); // pages finished on this visit
  const zoom = useRef<HTMLDialogElement>(null);
  useEffect(() => { if (open && !zoom.current?.open) zoom.current?.showModal(); }, [open]);
  const load = () => {
    void api.collection().then((b) => { setBook(b); setViewed((v) => v ?? seen()); setError(null); if (b.rewards?.pages.length) setCheer(b.rewards.pages); }, (e: ApiError) => setError(e));
    void api.ultimateCards().then((l) => setTotal(l.length), () => {});
  };
  useEffect(load, []);

  if (features && !features.includes("ultimate")) return <><h1>Collection</h1><p>Ultimate Team is not switched on yet.</p></>;
  if (!book || !viewed) return <><h1>Collection</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</>;
  const owned = new Map(book.cards.map((c) => [c.card_id, c]));
  const fresh = new Set(book.cards.filter((c) => !viewed.includes(c.card_id)).map((c) => c.card_id));
  const slots = book.pages.flatMap((p) => p.slots.map((slot) => ({ slot, series: p.series })));
  const positions = [...new Set(slots.map((x) => x.slot.position))].sort();
  const teams = [...new Set(slots.flatMap((x) => x.slot.team ?? []))].sort();
  const filtering = Object.values(f).some(Boolean);
  // rarity and rating describe owned cards only, so those two filters never reveal a missing one
  const shown = slots.filter(({ slot, series }) => {
    const c = owned.get(slot.card_id);
    return (f.show !== "owned" || c) && (f.show !== "missing" || !c) && (!f.pos || slot.position === f.pos) && (!f.team || slot.team === f.team) && (!f.series || series === f.series) &&
      (!f.name || slot.display_name.toLowerCase().includes(f.name.toLowerCase())) && (!f.rarity || c?.rarity === f.rarity) && (!f.min || (c?.shown ?? 0) >= Number(f.min));
  }).sort((x, y) => {
    const a = owned.get(x.slot.card_id), b = owned.get(y.slot.card_id);
    const best = (b?.shown ?? 0) - (a?.shown ?? 0);
    if (f.sort === "name") return x.slot.display_name.localeCompare(y.slot.display_name);
    if (f.sort === "team") return (x.slot.team ?? "~").localeCompare(y.slot.team ?? "~") || best;
    if (f.sort === "position") return x.slot.position.localeCompare(y.slot.position) || best;
    if (f.sort === "rarity") return (b ? RARITIES.indexOf(b.rarity) : -1) - (a ? RARITIES.indexOf(a.rarity) : -1) || best;
    return best;
  });
  const view = (id: string) => {
    const next = [...new Set([...viewed, id])];
    setViewed(next);
    localStorage.setItem(SEEN, JSON.stringify(next));
    setNote("");
    void api.ultimateCard(id).then(setOpen, (e: ApiError) => setError(e));
  };
  const mine = open && book.cards.find((c) => c.card_id === open.card_id);
  const act = (p: Promise<unknown>, said: string) => p.then(() => { setNote(said); load(); }, (e: ApiError) => setNote(e.message));
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <>
      <h1>Collection: {book.unique} of {total || "…"} cards</h1>
      <p>{book.copies - book.unique} duplicate {book.copies - book.unique === 1 ? "copy" : "copies"}. Series: {SERIES.map((s) => `${s} ${book.cards.filter((c) => c.series === s).length}`).join(", ")}.</p>
      {features?.includes("packs") && <p>Coins: <b>{book.coins}</b>. Training points: <b>{book.training}</b>.</p>}
      {cheer.length > 0 && <p className="cheer" role="status">Page complete: {cheer.join("; ")}. Your coins have been added.</p>}
      {open && (
        <dialog ref={zoom} className="zoom stack" aria-label={open.display_name} onClose={() => setOpen(null)}>
          <form method="dialog"><button type="submit" className="btn ghost">Close</button></form>
          <div className="ucard-stage"><UltimateCard card={open} key={open.card_id} used={mine?.used} /></div>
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
        </dialog>
      )}
      <div className="filters">
        <label>Name <input type="text" value={f.name} onChange={set("name")} /></label>
        <label>Position <select value={f.pos} onChange={set("pos")}><option value="">All</option>{positions.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Team <select aria-label="Team" value={f.team} onChange={set("team")}><option value="">All</option>{teams.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Sort by <select aria-label="Sort by" value={f.sort} onChange={set("sort")}><option value="">Default</option>{["rating", "name", "team", "position", "rarity"].map((p) => <option key={p} value={p}>{p[0].toUpperCase() + p.slice(1)}</option>)}</select></label>
        <label>Rarity <select value={f.rarity} onChange={set("rarity")}><option value="">All</option>{RARITIES.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Series <select value={f.series} onChange={set("series")}><option value="">All</option>{SERIES.map((p) => <option key={p}>{p}</option>)}</select></label>
        <label>Rating at least <input type="number" min={0} max={99} value={f.min} onChange={set("min")} /></label>
        {(["missing", "owned"] as const).map((k) => (
          <label key={k} className="check"><input type="checkbox" checked={f.show === k} onChange={(e) => setF({ ...f, show: e.target.checked ? k : "" })} />Show only {k}</label>
        ))}
      </div>
      {book.cards.length === 0 && <div className="row"><p>No cards yet.</p><ButtonLink href="/packs">Open your free Starter pack</ButtonLink></div>}
      {filtering ? (
        <section aria-label="Matching slots" className="album">
          <p role="status">{shown.length} shown</p>
          <ul className="slots">{shown.map(({ slot }, i) => (
            <li key={slot.card_id}><Slot slot={slot} card={owned.get(slot.card_id)} fresh={fresh.has(slot.card_id)} order={i % 12} onZoom={view} /></li>
          ))}</ul>
        </section>
      ) : <Album pages={book.pages} owned={owned} fresh={fresh} onZoom={view} />}
      {book.cards.some((c) => c.credit) && (
        <details className="small"><summary>Photo credits</summary>
          <ul>{book.cards.filter((c) => c.credit).map((c) => <li key={c.card_id}>{c.display_name}: <External href={c.credit_url}>{c.credit}</External></li>)}</ul>
        </details>
      )}
    </>
  );
}
