"use client";
import { useEffect, useRef, useState } from "react";
import Face from "@/components/Face";
import UltimateCard from "@/components/card/UltimateCard";
import { api, type Pick, type SlotName, type UCard } from "@/lib/api";
import External from "@/components/External";

const SPOTS: Record<SlotName, [number, number]> = { // percent across and down the field
  DEF: [50, 14], WR1: [12, 45], TE: [31, 45], WR2: [88, 45], FLEX: [73, 62], QB: [50, 62], RB1: [33, 84], RB2: [67, 84],
};
const surname = (name: string) => name.split(" ").slice(1).join(" ") || name;

/** A picked player: the Ultimate card (it flips) if there is one, else the picture and name. */
function Shown({ slot, p, onClose }: { slot: SlotName; p: Pick; onClose: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  const [card, setCard] = useState<UCard | null>(null);
  useEffect(() => {
    box.current?.showModal();
    if (p.card_id) api.ultimateCard(p.card_id).then(setCard, () => {}); // cards off: the picture stays
  }, [p.card_id]);
  return (
    <dialog ref={box} className="card stack pick-card" aria-label={`${p.name}, ${slot}`} onClose={onClose}>
      {card ? <UltimateCard card={card} /> : <><Face url={p.picture} alt="" /><h2>{p.name}</h2><p>{slot}</p><Credit p={p} /></>}
      <button type="button" className="btn" onClick={() => box.current?.close()}>Close</button>
    </dialog>
  );
}

function Credit({ p }: { p: Pick }) {
  return p.credit ? <p className="muted small">Photo of {p.name}: <External href={p.credit_url}>{p.credit}</External></p> : null;
}

/** The lineup on a field. An empty circle chooses its slot, a filled one shows the player. */
export default function Field({ picks, on, onSlot }: { picks: Partial<Record<SlotName, Pick>>; on?: SlotName; onSlot?: (s: SlotName) => void }) {
  const [shown, setShown] = useState<SlotName | null>(null);
  const credited = Object.values(picks).filter((p) => p.credit);
  return (
    <>
      <div className="field-board" role="group" aria-label={`Lineup board: ${Object.keys(picks).length} of 8 filled`}>
        {(Object.keys(SPOTS) as SlotName[]).map((slot) => {
          const [x, y] = SPOTS[slot], p = picks[slot];
          return (
            <button key={slot} type="button" className={`spot ${p ? "full" : ""} ${on === slot ? "on" : ""}`} style={{ left: `${x}%`, top: `${y}%` }}
              disabled={!p && !onSlot} aria-label={p ? `${slot}: ${p.name}, show card` : `${slot}: empty, choose`} aria-current={on === slot || undefined}
              onClick={() => (p ? setShown(slot) : onSlot?.(slot))}>
              <span className="dot">{p ? <Face url={p.picture} /> : slot}</span>
              {p && <span className="who">{surname(p.name)}</span>}
            </button>
          );
        })}
      </div>
      {credited.length > 0 && <div className="credits">{credited.map((p) => <Credit key={p.player_id} p={p} />)}</div>}
      {shown && picks[shown] && <Shown slot={shown} p={picks[shown]} onClose={() => setShown(null)} />}
    </>
  );
}
