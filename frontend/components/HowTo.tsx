"use client";
import { useEffect, useRef, useState } from "react";
import { signedIn } from "@/lib/account";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import Icon, { type IconName } from "./Icon";

export const SEEN = "huddle-howto";

const CARDS: { icon: IconName; title: string; text: string }[] = [
  { icon: "star", title: `Welcome to ${APP_NAME}`, text: "Football trivia from real player data. Pick any mode on the home page: name the player, work out the mystery career, fill the grid or build a dream team." },
  { icon: "flame", title: "XP, levels and streaks", text: "Right answers earn XP and coins. Every level gives a gift, and a hot streak can drop a free pack. Each mode has a daily XP limit; nothing is ever taken away." },
  { icon: "pack", title: "Coins and packs", text: "Spend coins on packs of player cards. You start with a free one. Coins pile up with no limit." },
  { icon: "book", title: "Cards and your album", text: "Every card goes into your sticker album. Extra copies turn into upgrades." },
  { icon: "swords", title: "Season and Battles", text: "Field a squad from your cards, play a full season, or send cards head to head." },
  { icon: "calendar", title: "The daily challenge", text: "One hard run with three lives, the same for everyone. It pays the most XP and coins, and the day's top three win an Ultimate pack." },
  { icon: "podium", title: "The leaderboard", text: "Make an account to put your scores on the board. That is all you need. We count only daily totals, such as packs opened, with no third-party analytics or trackers: huddle up!" },
];

const seen = () => { try { return localStorage.getItem(SEEN) !== null; } catch { return true; } };

/** The first-visit walkthrough. Seen is kept per account when signed in, else in this browser. */
export default function HowTo() {
  const [at, setAt] = useState<number | null>(null);
  const box = useRef<HTMLDialogElement>(null);
  const forward = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const open = () => setAt(0);
    window.addEventListener("howto", open);
    if (seen()) {
      // seen before signing up, or the save failed: tell the account now
      if (signedIn()) api.progress().then((p) => (p.howto ? undefined : api.howtoSeen()), () => {});
    } else {
      // an account that already saw it on another device is left alone
      if (signedIn()) api.progress().then((p) => (p.howto ? localStorage.setItem(SEEN, "1") : open()), () => {});
      else open();
    }
    return () => window.removeEventListener("howto", open);
  }, []);
  useEffect(() => {
    if (at === null || box.current?.open) return;
    box.current?.showModal();
    forward.current?.focus(); // not Skip, which comes first
  }, [at]);
  const done = () => {
    try { localStorage.setItem(SEEN, "1"); } catch { /* private mode: it shows again next time */ }
    if (signedIn()) void api.howtoSeen().catch(() => {});
    setAt(null);
  };
  const card = CARDS[at ?? 0], last = at === CARDS.length - 1;
  const go = (step: number) => {
    const to = Math.min(CARDS.length - 1, Math.max(0, (at ?? 0) + step));
    if (to === 0) forward.current?.focus(); // Back is about to leave
    setAt(to);
  };
  const close = () => box.current?.close(); // a real close, so focus returns to where it was; onClose finishes
  if (at === null) return null;
  return (
    <dialog ref={box} className="howto" aria-labelledby="howto-title" onClose={done}
      onKeyDown={(e) => { if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); }}>
      <div aria-live="polite">
        <div className="howto-card" key={at}>
          <span className="howto-art"><Icon name={card.icon} /></span>
          <h2 id="howto-title">{card.title}</h2>
          <p>{card.text}</p>
        </div>
      </div>
      <p className="howto-dots"><span className="sr-only">Card {at + 1} of {CARDS.length}</span>
        {CARDS.map((c, i) => <i key={c.title} className={i === at ? "on" : undefined} aria-hidden="true" />)}</p>
      <div className="howto-row">
        <button type="button" className="btn quiet howto-skip" onClick={close}>Skip</button>
        {at > 0 && <button type="button" className="btn ghost" onClick={() => go(-1)}>Back</button>}
        <button type="button" className="btn" ref={forward} onClick={() => (last ? close() : go(1))}>{last ? "Let's play" : "Next"}</button>
      </div>
    </dialog>
  );
}
