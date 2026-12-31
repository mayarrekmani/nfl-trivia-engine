"use client";
import { useEffect, useRef, useState } from "react";
import UltimateCard from "@/components/card/UltimateCard";
import ErrorPanel from "@/components/ErrorPanel";
import Face from "@/components/Face";
import Skeleton from "@/components/Skeleton";
import { api, ApiError, type Collection, type OwnedCard, type Squad, type UCard } from "@/lib/api";
import { FILE_NAME } from "@/lib/brand";
import { squadImage } from "@/lib/squadImage";
import ButtonLink from "@/components/ButtonLink";
import External from "@/components/External";

type Drag = { id: string; x0: number; y0: number; x: number; y: number; moving: boolean };

/** On a phone a board square has room for the last name only; the first stays for screen readers. */
function Short({ name }: { name: string }) {
  const at = name.indexOf(" ");
  return at < 0 ? name : <><span className="first">{name.slice(0, at)} </span>{name.slice(at + 1)}</>;
}

/** The eight slots as a lineup board. Drag a card onto a slot with a mouse or a finger (the face is
 *  the handle on touch), or choose a slot and then a card. Every change is saved at once. */
const ROLES: Record<string, string> = {
  QB: "The quarterback throws the passes and counts for the most.", RB: "Running backs carry the ball.",
  WR: "Receivers catch passes downfield.", TE: "The tight end blocks and catches.",
  FLEX: "The flex takes an extra runner, receiver or tight end.", DEF: "The defender stands for your whole defense.",
};

/** `emptyNote` replaces what an empty slot means, for a screen where it does not count as 0 power. */
export default function SquadBuilder({ onChange, emptyNote }: { onChange: () => void; emptyNote?: string }) {
  const [squad, setSquad] = useState<Squad | null>(null);
  const [book, setBook] = useState<Collection | null>(null);
  const [at, setAt] = useState<string | null>(null); // the chosen slot
  const [card, setCard] = useState<UCard | null>(null);
  const [drag, show] = useState<Drag | null>(null);
  const moving = useRef<Drag | null>(null); // the drop must see the last move, rendered or not
  const setDrag = (d: Drag | null) => { moving.current = d; show(d); };
  const dragged = useRef(false); // the click that ends a drag is not a choice
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const load = () => {
    void api.squad().then(setSquad, (e: ApiError) => setError(e));
    void api.collection().then((b) => { setBook(b); setError(null); }, (e: ApiError) => setError(e));
  };
  useEffect(load, []);

  const held = squad?.slots.find((s) => s.slot === at)?.card?.card_id;
  useEffect(() => {
    setCard(null); // eslint-disable-line react-hooks/set-state-in-effect
    let live = true;
    if (held) api.ultimateCard(held).then((c) => { if (live) setCard(c); }, () => {});
    return () => { live = false; };
  }, [held]);

  if (!squad || !book) return error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />;

  const mine = new Map(book.cards.map((c) => [c.card_id, c]));
  const inSlot = new Map(squad.slots.flatMap((s) => (s.card ? [[s.card.card_id, s.slot] as const] : [])));
  const fits = (c: OwnedCard, slot: string) => !!squad.slots.find((s) => s.slot === slot)?.accepts.includes(c.group ?? "");

  const act = (p: () => Promise<Squad>, said: string) => {
    if (busy) return;
    setBusy(true);
    p().then((s) => { setSquad(s); setNote(said); onChange(); }, (e: ApiError) => setNote(e.message)).finally(() => setBusy(false));
  };
  const put = (slot: string, id: string | null) => {
    const next: Record<string, string | null> = {};
    for (const s of squad.slots) next[s.slot] = s.card && s.card.card_id !== id ? s.card.card_id : null;
    next[slot] = id;
    act(() => api.saveSquad(next), id ? `${mine.get(id)?.display_name} is in at ${slot}.` : `${slot} is empty.`);
  };
  // a chosen slot takes the card; without one it goes to the first empty slot that accepts it
  const choose = (c: OwnedCard) => {
    const slot = at && fits(c, at) ? at : squad.slots.find((s) => !s.card && fits(c, s.slot))?.slot;
    if (slot) put(slot, c.card_id);
    else setNote(`Choose a slot for ${c.display_name} first.`);
  };
  const drop = (d: Drag) => {
    const slot = document.elementFromPoint(d.x, d.y)?.closest<HTMLElement>("[data-slot]")?.dataset.slot;
    const c = mine.get(d.id);
    if (!slot || !c) return;
    if (fits(c, slot)) put(slot, c.card_id);
    else setNote(`${slot} does not take a ${c.position}. It takes ${squad.slots.find((s) => s.slot === slot)!.accepts.join(", ")}.`);
  };

  const tray = book.cards.filter((c) => (at ? fits(c, at) : c.group && squad.slots.some((s) => s.accepts.includes(c.group!))))
    .sort((a, b) => b.shown - a.shown);
  const empty = squad.slots.filter((s) => !s.card).length;
  // only the slots the Dream Team fills change, so it can never empty the squad
  const fromDream = async () => {
    const picks = Object.entries(await api.squadFromDreamTeam()).filter((p): p is [string, string] => !!p[1]);
    if (!picks.length) throw new ApiError(409, "No paid Dream Team with cards you own yet.");
    const used = new Set(picks.map((p) => p[1]));
    const kept = squad.slots.map((s) => [s.slot, s.card && !used.has(s.card.card_id) ? s.card.card_id : null] as const);
    return api.saveSquad({ ...Object.fromEntries(kept), ...Object.fromEntries(picks) });
  };
  const share = async () => {
    const blob = await squadImage(squad);
    if (!blob) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = `${FILE_NAME}-squad.png`; a.click();
    URL.revokeObjectURL(a.href);
  };

  // the slot to work on next, in words: an empty one first, else the lowest rated
  const gap = squad.slots.find((x) => !x.card) ?? [...squad.slots].sort((a, b) => a.card!.shown - b.card!.shown)[0];
  const hint = gap && `Your ${gap.slot} slot ${gap.card ? `is your weakest link (${gap.card.shown}).` : "is empty."} ${ROLES[gap.slot.replace(/\d/, "")] ?? ""}`;

  return (
    <section className={`builder stack${emptyNote ? " battle" : ""}`} aria-labelledby="builder-h">
      <h2 id="builder-h">Your squad</h2>
      <p className="team-overall">Team overall <b className="num">{squad.overall}</b></p>
      {empty > 0 && <p><strong>Warning:</strong> {empty} empty {empty === 1 ? "slot" : "slots"}{emptyNote ?? `${empty === 1 ? " counts" : " count"} as 0 power.`}</p>}
      {hint && <p className="small">{hint}</p>}
      <div className="row">
        <button type="button" className="btn" disabled={busy} onClick={() => act(api.autoSquad, "Your best cards are in.")}>Generate my best lineup</button>
        <button type="button" className="btn ghost" disabled={busy} onClick={() => act(fromDream, "Loaded from your best Dream Team.")}>Start from my best Dream Team</button>
        <button type="button" className="btn ghost" onClick={() => void share()}>Download squad image</button>
      </div>
      <ul className="lineup-board">
        {squad.slots.map((s) => {
          const c = s.card && mine.get(s.card.card_id);
          const target = drag?.moving && mine.get(drag.id) && fits(mine.get(drag.id)!, s.slot);
          return (
            <li key={s.slot} data-pos={s.slot}>
              <button type="button" data-slot={s.slot} className={`lineup-slot${at === s.slot ? " on" : ""}${target ? " target" : ""}`} aria-pressed={at === s.slot}
                onClick={() => setAt(at === s.slot ? null : s.slot)}>
                <b>{s.slot}</b>
                <Face url={c?.picture} />
                <span className="name">{s.card ? <Short name={s.card.display_name} /> : "Empty"}</span>
                {s.card && <span className="num">{s.card.shown}</span>}
              </button>
            </li>
          );
        })}
      </ul>
      <p role="status">{note}</p>
      <h3>{at ? `Cards for ${at}` : "Your cards"}</h3>
      {tray.length === 0 && <div className="row"><p>No card fits yet.</p><ButtonLink href="/packs">Open a pack</ButtonLink></div>}
      <ul className="tray">
        {tray.map((c) => (
          <li key={c.card_id}>
            <button type="button" className="tray-card" disabled={busy}
              onDragStart={(e) => e.preventDefault()} // or Firefox drags the picture and cancels the pointer
              onPointerDown={(e) => { if (e.button !== 0) return; dragged.current = false; e.currentTarget.setPointerCapture(e.pointerId); setDrag({ id: c.card_id, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, moving: false }); }}
              onPointerMove={(e) => { const d = moving.current; if (d?.id === c.card_id && d.moving) window.scrollBy(0, e.clientY < 90 ? -14 : e.clientY > window.innerHeight - 90 ? 14 : 0); if (d?.id === c.card_id) setDrag({ ...d, x: e.clientX, y: e.clientY, moving: d.moving || Math.hypot(e.clientX - d.x0, e.clientY - d.y0) > 8 }); }}
              onPointerUp={(e) => { const d = moving.current; if (d?.moving) { dragged.current = true; setTimeout(() => { dragged.current = false; }); drop({ ...d, x: e.clientX, y: e.clientY }); } setDrag(null); }}
              onPointerCancel={() => setDrag(null)}
              onClick={() => { if (dragged.current) dragged.current = false; else choose(c); }}>
              <Face url={c.picture} />
              <span className="name">{c.display_name}</span>
              <span className="small num">{c.position} {c.shown}{inSlot.has(c.card_id) ? `, in ${inSlot.get(c.card_id)}` : ""}</span>
            </button>
          </li>
        ))}
      </ul>
      {at && held && (
        <div className="stack">
          <div className="ucard-stage">{card && <UltimateCard key={card.card_id} card={card} />}</div>
          <div><button type="button" className="btn ghost" disabled={busy} onClick={() => put(at, null)}>Take out of {at}</button></div>
        </div>
      )}
      {drag?.moving && <div className="drag-ghost" aria-hidden="true" style={{ left: drag.x, top: drag.y }}>{mine.get(drag.id)?.display_name}</div>}
      {book.cards.some((c) => c.credit) && (
        <details className="small"><summary>Photo credits</summary>
          <ul>{book.cards.filter((c) => c.credit).map((c) => <li key={c.card_id}>{c.display_name}: <External href={c.credit_url}>{c.credit}</External></li>)}</ul>
        </details>
      )}
    </section>
  );
}
