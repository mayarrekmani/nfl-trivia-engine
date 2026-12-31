"use client";
import { useEffect, useRef, useState } from "react";
import { wake, WAKE_LIMIT_MS } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { useMeta } from "@/lib/useMeta";

const SHOW_MS = 1500; // a quicker answer never shows the screen
const HOLD_MS = 800; // once shown, long enough not to flash
const EXPLAIN_MS = 5000;
const TIPS = [
  "Tip: your first Starter pack is free.",
  "Name the mystery player before the clues run out.",
  "Tip: a hot streak can drop a free pack.",
  "Can you fill every square of the grid?",
  "Tip: no account needed to play. Make one to join the leaderboard.",
  "Build a dream team and see how close you get to the best lineup.",
  "Tip: extra copies of a card turn into upgrades.",
];

/** The full-screen wait for a sleeping server (R1112-R1114). The page behind it is already there. */
export default function Waking() {
  const meta = useMeta();
  const [awake, setAwake] = useState(false);
  const [ms, setMs] = useState(0);
  const [round, setRound] = useState(0);
  const box = useRef<HTMLDialogElement>(null);
  const ready = meta !== null; // only an awake server can send it, however late
  const closed = ms < SHOW_MS ? ready || ms === 0 : ready && ms >= SHOW_MS + HOLD_MS;
  const done = ready && (ms < SHOW_MS || ms >= SHOW_MS + HOLD_MS);

  useEffect(() => {
    let live = true;
    void wake(round > 0).then((ok) => { if (live && ok) setAwake(true); });
    return () => { live = false; };
  }, [round]);
  useEffect(() => {
    if (done) return;
    const start = Date.now() - (round ? SHOW_MS : 0); // after "Try again" the screen stays up
    const id = setInterval(() => setMs(Date.now() - start), 250);
    return () => clearInterval(id);
  }, [done, round]);
  useEffect(() => {
    const d = box.current;
    if (!d) return;
    if (closed) d.close(); // a real close, so focus goes back to where it was
    else if (!d.open) d.showModal();
  }, [closed]);

  const failed = !ready && ms >= WAKE_LIMIT_MS;
  const steps = [["Warming up", awake || meta !== null], ["Finding your game", meta !== null], ["Ready", ready]] as const;
  const now = steps.findIndex(([, ok]) => !ok);
  return (
    <dialog ref={box} className="waking" aria-label={`Loading ${APP_NAME}`} onCancel={(e) => e.preventDefault()}
      onClose={() => { if (!closed) box.current?.showModal(); }}>{/* a second Escape closes anyway */}
      {!closed && (
      <div className="waking-in">
        <svg className="waking-ball" viewBox="0 0 120 72" width="160" height="96" aria-hidden="true">
          <path className="skin" d="M4 36C24 2 96 2 116 36 96 70 24 70 4 36Z" />
          <path className="lace" d="M40 36h40M48 29v14M56 28v16M64 28v16M72 29v14M22 18c6 12 6 24 0 36M98 18c-6 12-6 24 0 36" />
        </svg>
        <p className="waking-name">{APP_NAME}</p>
        {failed ? (
          <div role="alert" className="stack">
            <p>We could not reach the game server. It may still be waking up, or your connection dropped.</p>
            <button type="button" className="btn" onClick={() => { setMs(SHOW_MS); setRound((r) => r + 1); }}>Try again</button>
          </div>
        ) : (
          <>
            <div className="waking-field" aria-hidden="true"><span style={{ width: `${ready ? 100 : Math.min(92, ms / 600)}%` }} /></div>
            <p role="status">{ms < EXPLAIN_MS ? "Loading your game." : "Waking up the server. The first visit can take up to a minute."}</p>
            <ol className="waking-steps">
              {steps.map(([label, ok], i) => (
                <li key={label} className={ok ? "done" : i === now ? "now" : undefined} aria-current={i === now ? "step" : undefined}>
                  {label}<span className="sr-only">{ok ? ", done" : ""}</span>
                </li>
              ))}
            </ol>
            <p className="small waking-tip">{TIPS[Math.floor(ms / 4000) % TIPS.length]}</p>
            {ms >= EXPLAIN_MS && <p className="small num">{Math.floor(ms / 1000)} seconds so far</p>}
          </>
        )}
      </div>)}
    </dialog>
  );
}
