"use client";
import Rarity from "@/components/card/Rarity";
import { useRef, useState } from "react";
import type { AlbumPage, AlbumSlot, OwnedCard } from "@/lib/api";

/** The face on a sticker: lazy, over a drawn placeholder that stays if the link is dead. */
function Art({ url }: { url: string | null }) {
  const [broken, setBroken] = useState<string | null>(null);
  return (
    <span className="slot-art" aria-hidden="true">
      <svg viewBox="0 0 100 100"><circle cx="50" cy="36" r="19" /><path d="M14 100c0-27 16-41 36-41s36 14 36 41z" /></svg>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      {url && broken !== url && <img src={url} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(url)} />}
    </span>
  );
}

/** One numbered place in the album: the card as a sticker, or an empty outline with its name. */
export function Slot({ slot, card, fresh, order, onZoom }: { slot: AlbumSlot; card?: OwnedCard; fresh: boolean; order: number; onZoom: (id: string) => void }) {
  if (!card) return (
    <div className="slot missing" role="img" aria-label={`Slot ${slot.no}, ${slot.display_name}, missing`}>
      <span className="slot-no">{slot.no}</span>
      <svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="36" r="19" /><path d="M14 100c0-27 16-41 36-41s36 14 36 41z" /></svg>
      <span className="slot-name">{slot.display_name}</span>
      <span className="slot-meta">{slot.position}, missing</span>
    </div>
  );
  return (
    <div className={`slot sticker ${card.rarity.toLowerCase()}${fresh ? " fresh" : ""}`}
      style={{ "--team": card.colors?.[0] ?? "#334155", "--team2": card.colors?.[1] ?? "#94A3B8", "--i": order } as React.CSSProperties}>
      <Art url={card.picture} />
      <span className="slot-no">{slot.no}</span>
      {card.quantity > 1 && <span className="slot-dup">x{card.quantity}</span>}
      <b className="slot-rating">{card.shown}</b>
      <span className="slot-name">{card.display_name}</span>
      <span className="slot-meta">{card.position}, <Rarity rarity={card.rarity} /></span>
      {fresh && <span className="slot-new">NEW</span>}
      <button type="button" className="slot-open" onClick={() => onZoom(card.card_id)}
        aria-label={`Slot ${slot.no}, ${card.display_name}, owned${card.quantity > 1 ? `, ${card.quantity} copies` : ""}${fresh ? ", new" : ""}`} />
    </div>
  );
}

/** The pages, turned by button, arrow key or swipe, with a table of contents. */
export default function Album({ pages, owned, fresh, onZoom }: { pages: AlbumPage[]; owned: Map<string, OwnedCard>; fresh: Set<string>; onZoom: (id: string) => void }) {
  const have = (p: AlbumPage) => p.slots.filter((s) => owned.has(s.card_id)).length;
  // open at the first page with something new to stick in
  const [at, setAt] = useState(() => Math.max(0, pages.findIndex((p) => p.slots.some((s) => fresh.has(s.card_id)))));
  const [back, setBack] = useState(false);
  const down = useRef<number | null>(null);
  const page = pages[Math.min(at, pages.length - 1)];
  if (!page) return <p>The album has no pages yet.</p>;
  const go = (i: number) => {
    if (i < 0 || i >= pages.length || i === at) return;
    setBack(i < at);
    setAt(i);
  };
  const n = have(page), total = pages.reduce((sum, p) => sum + p.slots.length, 0);
  return (
    <section className="album stack" aria-label="Album"
      onKeyDown={(e) => { if (e.key === "ArrowRight") go(at + 1); if (e.key === "ArrowLeft") go(at - 1); }}>
      <p>Album: <b className="num">{Math.round((100 * pages.reduce((sum, p) => sum + have(p), 0)) / total)}%</b> complete</p>
      <details>
        <summary>Contents, {pages.length} pages</summary>
        <ol className="toc">{pages.map((p, i) => (
          <li key={p.key}><button type="button" aria-current={i === at ? "page" : undefined}
            onClick={(e) => { go(i); e.currentTarget.closest("details")?.removeAttribute("open"); }}>{p.title}, {have(p)} of {p.slots.length}</button></li>
        ))}</ol>
      </details>
      <div className="album-nav">
        <button type="button" className="btn ghost" onClick={() => go(at - 1)} aria-disabled={at === 0}>Previous page</button>
        <button type="button" className="btn ghost" onClick={() => go(at + 1)} aria-disabled={at === pages.length - 1}>Next page</button>
      </div>
      <div key={page.key} className={`album-page${back ? " back" : ""}${n === page.slots.length ? " done" : ""}`}
        onPointerDown={(e) => { down.current = e.clientX; }}
        onPointerUp={(e) => { const moved = down.current === null ? 0 : e.clientX - down.current; down.current = null; if (Math.abs(moved) > 60) go(at + (moved < 0 ? 1 : -1)); }}>
        <h2>{page.title}</h2>
        <p role="status">{n} / {page.slots.length} on this page{n === page.slots.length ? ". Page complete." : ""} <span className="small muted">Page {at + 1} of {pages.length}</span></p>
        <progress max={page.slots.length} value={n} aria-label={`${page.title} progress`} />
        <ul className="slots">{page.slots.map((s, i) => (
          <li key={s.card_id}><Slot slot={s} card={owned.get(s.card_id)} fresh={fresh.has(s.card_id)} order={i} onZoom={onZoom} /></li>
        ))}</ul>
      </div>
    </section>
  );
}
