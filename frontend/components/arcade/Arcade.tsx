"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useArcade } from "@/lib/arcade";
import { hapticsOff, setHapticsOff, type Cue } from "@/lib/sound";
import { useMeta } from "@/lib/useMeta";
import Avatar from "../avatar/Avatar";
import Icon from "../Icon";
import Gifts, { giftText } from "./Gifts";
import XpBar from "./XpBar";

const BANNERS: Partial<Record<Cue, string>> = {
  correct: "Touchdown!", streak: "Pick six!", wrong: "Fumble!", warning: "Two-minute warning",
  levelup: "Level up!", surprise: "Surprise round: double XP",
};

/** A one-second burst on a canvas that never takes a click. */
export function confetti(canvas: HTMLCanvasElement) {
  const ctx = canvas.getContext("2d");
  if (!ctx || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  canvas.width = innerWidth; canvas.height = innerHeight;
  const colors = ["#FFC21A", "#4ADE80", "#7DB2FF", "#F2F4EF", "#FF8A80"];
  const bits = Array.from({ length: 90 }, (_, i) => ({
    x: innerWidth / 2, y: innerHeight / 3, vx: (Math.random() - 0.5) * 14, vy: -Math.random() * 10 - 2, c: colors[i % colors.length],
  }));
  let frames = 80;
  const draw = () => {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (!frames--) return;
    for (const b of bits) {
      b.x += b.vx; b.y += b.vy; b.vy += 0.4;
      ctx.fillStyle = b.c;
      ctx.fillRect(b.x, b.y, 8, 5);
    }
    requestAnimationFrame(draw);
  };
  draw();
}

/** HUD, announcer banners, confetti and the "Enter for next" key. Renders nothing visible while the arcade is off. */
export default function Arcade() {
  const { on, progress: p, reward } = useArcade();
  const [toasts, setToasts] = useState<string[]>([]);
  useEffect(() => {
    const got = [...(reward?.achievements ?? []).map((a) => `Achievement: ${a}`), ...(reward?.quests ?? []).map((q) => `Quest done: ${q}`)];
    if (!got.length) return;
    setToasts(got); // eslint-disable-line react-hooks/set-state-in-effect
    const gone = window.setTimeout(() => setToasts([]), 4000);
    return () => clearTimeout(gone);
  }, [reward]);
  const [banner, setBanner] = useState<{ text: string; n: number } | null>(null);
  const [noBuzz, setNoBuzz] = useState(false);
  const canvas = useRef<HTMLCanvasElement>(null);
  const features = useMeta()?.features;
  const hasAvatar = features?.includes("avatar");
  useEffect(() => { setNoBuzz(hapticsOff()); }, []); // eslint-disable-line react-hooks/set-state-in-effect

  useEffect(() => {
    if (!on) return;
    let n = 0, gone = 0;
    const heard = (e: Event) => {
      const name = (e as CustomEvent<Cue>).detail, text = BANNERS[name];
      if (!text) return;
      setBanner({ text, n: ++n });
      clearTimeout(gone);
      gone = window.setTimeout(() => setBanner(null), 1100);
      if (name === "levelup" && canvas.current) confetti(canvas.current);
    };
    // one keypress to play on: Enter anywhere that is not itself a control
    const enter = (e: KeyboardEvent) => {
      if (e.key !== "Enter" || e.repeat || (e.target as HTMLElement).closest("a,button,input,select,summary,textarea") || document.querySelector("dialog[open]")) return;
      document.querySelector<HTMLButtonElement>("[data-next]:not(:disabled)")?.click();
    };
    window.addEventListener("cue", heard);
    window.addEventListener("keydown", enter);
    return () => { window.removeEventListener("cue", heard); window.removeEventListener("keydown", enter); clearTimeout(gone); };
  }, [on]);

  return (
    <>
      {!(on && p) && (!features || features.includes("arcade")) && <div className="hud hud-wait" aria-hidden="true"><div className="wrap" /></div>}
      {on && p && (
        <section className="hud" aria-label="Your progress">
          <div className="wrap">
            {hasAvatar && (
              <Link href="/profile" className="hud-me num" title={`Edit profile${p.avatar?.team_name ? `: ${p.avatar.team_name}` : ""}`}>
                <Avatar look={p.avatar} size={40} />
                <span>#{p.avatar?.number ?? 0} <small>Edit<span className="sr-only"> profile</span></small></span>
              </Link>
            )}
            <Link href="/" className="hud-level num">Lv {p.level}<span className="hud-title"> {p.title}</span></Link>
            <XpBar p={p} />
            {p.next_gift && (
              <span className={`hud-gift num${p.next_gift.pack ? " big" : ""}`} title={`Level ${p.next_gift.level} gift: ${giftText(p.next_gift)}`}>
                <span aria-hidden="true">{p.next_gift.pack ? "PACK " : "+"}{p.next_gift.pack ? "" : p.next_gift.coins}</span>
                <span className="sr-only">Level {p.next_gift.level} gift: {giftText(p.next_gift)}</span>
              </span>
            )}
            <span className="num" title="Correct rounds in a row"><Icon name="flame" /> <span className="sr-only">Streak </span>{p.streak}</span>
            <span className="num hud-day">{p.day_streak}<span className="sr-only">{p.day_streak === 1 ? " day" : " days"} played in a row</span><span aria-hidden="true">d</span></span>
            {p.quests && p.quests.length > 0 && (
              <Link href="/" className="hud-quests num">
                <span className="hud-title">Quests </span>{p.quests.filter((q) => !q.weekly && q.value >= q.goal).length}/3
                <progress max={3} value={p.quests.filter((q) => !q.weekly && q.value >= q.goal).length} aria-label="Daily quests done" />
              </Link>
            )}
            <button type="button" className="hud-buzz" aria-pressed={!noBuzz} onClick={() => { setHapticsOff(!noBuzz); setNoBuzz(!noBuzz); }}>Vibrate</button>
          </div>
        </section>
      )}
      <div className="toasts" role="status">{toasts.map((t) => <p key={t} className="toast">{t}</p>)}</div>
      {banner && <div key={banner.n} className="banner" aria-hidden="true">{banner.text}</div>}
      <canvas ref={canvas} className="confetti" aria-hidden="true" />
      <Gifts confetti={confetti} />
    </>
  );
}
