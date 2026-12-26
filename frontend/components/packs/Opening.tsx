"use client";
import { useEffect, useRef, useState } from "react";
import UltimateCard from "@/components/card/UltimateCard";
import { api, type Opened, type UCard, type UCardSummary } from "@/lib/api";
import { cue, hush } from "@/lib/sound";
import ButtonLink from "@/components/ButtonLink";

const RARITIES = ["Common", "Uncommon", "Rare", "Elite", "Iconic"];
const rank = (c: UCardSummary) => RARITIES.indexOf(c.rarity);
const CHARGE_MS = 1800, BURST_MS = 500;

// a new button takes the focus, so Enter walks through the whole pack. Outside the component:
// a new function each render would pull the focus back every time a card finishes loading
const focus = (el: HTMLElement | null) => el?.focus({ preventScroll: true });

/** The full-screen opening. The server already decided and saved every card; this only shows them.
 *  The shake and glow follow the best rarity in the pack. */
export default function Opening({ opened, onSeen, onDone }: { opened: Opened; onSeen?: () => void; onDone: () => void }) {
  const cards = opened.cards;
  const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [phase, setPhase] = useState<"charge" | "burst" | "one" | "all">(() => (calm() ? "all" : "charge"));
  const [at, setAt] = useState(0);
  const [full, setFull] = useState<Record<string, UCard>>({});
  const box = useRef<HTMLDialogElement>(null);
  const best = Math.max(0, ...cards.map(rank));

  useEffect(() => { if (!box.current?.open) box.current?.showModal(); }, []);
  useEffect(() => { if (phase === "all") onSeen?.(); }, [phase]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { // the card faces load while the pack charges
    for (const c of cards) api.ultimateCard(c.card_id).then((f) => setFull((m) => ({ ...m, [c.card_id]: f })), () => {});
  }, [cards]);
  useEffect(() => {
    if (phase !== "charge" && phase !== "burst") return;
    cue(phase);
    const t = setTimeout(() => setPhase(phase === "charge" ? "burst" : "one"), phase === "charge" ? CHARGE_MS : BURST_MS);
    return () => clearTimeout(t);
  }, [phase]);
  useEffect(() => { if (phase === "one") cue(rank(cards[at]) >= 3 ? "levelup" : "reveal"); }, [phase, at, cards]);

  const mark = (c: Opened["cards"][number]) => c.new === undefined ? null : (
    <p className={`pack-mark${c.new ? " new" : ""}`}>{c.new ? "NEW" : `Duplicate: ${c.points} training points if converted`}</p>
  );
  const card = (c: UCardSummary) => full[c.card_id]
    ? <UltimateCard card={full[c.card_id]} />
    : <p className="pack-plain"><b>{c.rating}</b> {c.display_name} <span className="small">{c.position}, {c.rarity}</span></p>;

  return (
    <dialog ref={box} className="opening" aria-labelledby="opening-h" onClose={onDone} style={{ "--power": best } as React.CSSProperties}>
      <div className={`opening-stage best-${RARITIES[best].toLowerCase()}`}>
        <h2 id="opening-h">Your pack</h2>
        {(phase === "charge" || phase === "burst") && (
          <div className={`foil-pack ${phase}`} aria-hidden="true"><span>{cards.length} cards</span></div>
        )}
        {phase === "one" && (
          <>
            <p role="status">Card {at + 1} of {cards.length}: {cards[at].display_name}, {cards[at].rarity}</p>
            {mark(cards[at])}
            <div key={at} className={`opening-card r-${cards[at].rarity.toLowerCase()}`}>{card(cards[at])}</div>
            <button type="button" className="btn" ref={focus} key={`n${at}`} onClick={() => (at + 1 < cards.length ? setAt(at + 1) : setPhase("all"))}>
              {at + 1 < cards.length ? "Next card" : "See them all"}
            </button>
          </>
        )}
        {phase !== "all" ? <button type="button" className="btn ghost" onClick={() => { hush(); setPhase("all"); }}>Skip</button> : (
          <>
            <ul className="pack-row">{cards.map((c, i) => <li key={i} className="pack-card" data-name={c.display_name}>{card(c)}{mark(c)}</li>)}</ul>
            <p>All cards are yours.</p>
            <div className="row"><ButtonLink href="/collection">Stick them in your album</ButtonLink><ButtonLink variant="quiet" href="/">Go to the hub for your next goal</ButtonLink></div>
            <p className="num">
              {opened.owned !== undefined && `Collection: ${opened.owned} of ${opened.total} cards. `}Coins left: {opened.coins}.
              {cards.some((c) => c.new === false) && " Convert duplicates in your album when you like; nothing is converted for you."}
            </p>
            <button type="button" className="btn" ref={focus} onClick={() => box.current?.close()}>Done</button>
          </>
        )}
      </div>
    </dialog>
  );
}
