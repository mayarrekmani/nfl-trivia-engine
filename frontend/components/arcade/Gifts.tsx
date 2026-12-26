"use client";
import { useEffect, useRef, useState } from "react";
import { api, type Gift } from "@/lib/api";
import { cue } from "@/lib/sound";

const title = (p: string) => p[0].toUpperCase() + p.slice(1);
export const giftText = (g: Gift) => `${g.coins} coins${g.pack ? ` and a ${title(g.pack)} pack` : ""}`;

/** The level-up celebration. Collect asks the server to pay; closing without it keeps them for the hub. */
export default function Gifts({ confetti }: { confetti: (c: HTMLCanvasElement) => void }) {
  const [gifts, setGifts] = useState<Gift[]>([]);
  const box = useRef<HTMLDialogElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const show = (e: Event) => {
      const d = (e as CustomEvent<{ gifts?: Gift[] }>).detail;
      if (d.gifts?.length) setGifts(d.gifts);
    };
    window.addEventListener("reward", show);
    window.addEventListener("gifts", show);
    return () => { window.removeEventListener("reward", show); window.removeEventListener("gifts", show); };
  }, []);
  useEffect(() => {
    if (!gifts.length || box.current?.open) return;
    box.current?.showModal();
    cue("levelup");
    if (canvas.current) confetti(canvas.current);
  }, [gifts, confetti]);
  const last = gifts.at(-1);
  const collect = () => { api.claimGifts().then((p) => window.dispatchEvent(new CustomEvent("snapshot", { detail: p })), () => {}); };
  return (
    <dialog ref={box} className="gift" aria-labelledby="gift-title" onClose={() => setGifts([])}>
      <canvas ref={canvas} className="confetti" aria-hidden="true" />
      {last && (
        <form method="dialog" className="stack">
          <p className="gift-level num">Level {last.level}</p>
          <h2 id="gift-title">Level up!</h2>
          <ul className="gift-list">
            {gifts.map((g) => (
              <li key={g.level}>
                <span className="gift-coins num">+{g.coins} coins</span>
                {g.pack && <span className="gift-pack">{title(g.pack)} pack, waiting on the Packs page</span>}
              </li>
            ))}
          </ul>
          <button className="btn" autoFocus onClick={collect}>Collect</button>
        </form>
      )}
    </dialog>
  );
}
