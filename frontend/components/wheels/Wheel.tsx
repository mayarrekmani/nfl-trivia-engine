"use client";
import { useState, type CSSProperties } from "react";
import Icon from "@/components/Icon";
import { cue } from "@/lib/sound";

const H = 44; // reel window height in px, matches wheels.css

/** One wheel as a value reel: the strip scrolls and lands on `value`, which is already known when the spin starts. */
export default function Wheel({ label, value, items, spin, idx, animate, locked, canReroll, busy, onLock, onReroll }: {
  label: string; value: string; items: string[]; spin: number; idx: number; animate: boolean; locked: boolean;
  canReroll: boolean; busy: boolean; onLock: () => void; onReroll: () => void;
}) {
  const [landedSpin, setLanded] = useState(-1);
  const landed = !animate || landedSpin === spin;
  const n = 14 + idx * 3;
  const pool = items.length ? items : ["···"];
  // Deterministic filler so the render stays pure; the last entry is the real result.
  const strip = animate ? [...Array.from({ length: n }, (_, i) => pool[(i * 7 + spin * 3 + idx) % pool.length]), value] : [value];
  const can = canReroll && !locked && !busy;
  const why = locked ? "Locked wheels do not move." : busy ? "Wait for the spin to finish." : "Rerolls close after your first answer.";
  return (
    <div className={`wheel ${landed ? "landed" : "spinning"} ${locked ? "locked" : ""}`} role="group" aria-label={`${label} wheel`} aria-busy={!landed}
      onKeyDown={(e) => { if (e.key.toLowerCase() === "l" && !e.ctrlKey && !e.metaKey && !e.altKey && !(e.target instanceof HTMLInputElement)) onLock(); }}>
      <div className="whead">
        <span className="wlabel">{label}</span>
        {locked && <span className="wlock"><Icon name="lock" />Locked</span>}
      </div>
      <div className="reel" aria-hidden="true">
        <div key={spin} className={`strip ${animate ? "go" : ""}`} style={{ "--n": n, "--d": `${1.2 + idx * 0.22}s`, "--h": `${H}px` } as CSSProperties} onAnimationEnd={() => { setLanded(spin); if (animate) cue("tick"); }}>
          {strip.map((s, i) => <span key={i}>{s}</span>)}
        </div>
      </div>
      <div className="wbtns">
        <button type="button" className="iconbtn" aria-pressed={locked} aria-label={`Lock ${label.toLowerCase()}`} aria-keyshortcuts="L" title={locked ? "Unlock" : "Lock"} onClick={onLock}>
          <Icon name={locked ? "lock" : "unlock"} />
        </button>
        <button type="button" className="iconbtn" aria-label={`Reroll ${label.toLowerCase()}`} aria-disabled={!can} title={can ? "Reroll" : why} onClick={() => can && onReroll()}>
          <Icon name="reroll" />
        </button>
      </div>
      <span className="sr-only">{`${label}: ${value}${locked ? ", locked" : ""}`}</span>
    </div>
  );
}
