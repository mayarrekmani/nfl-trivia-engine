"use client";
import { useEffect, useRef, useState } from "react";
import type { Wedge } from "@/lib/api";
import { cue } from "@/lib/sound";

const SIZE = 400, C = SIZE / 2, R = C - 12, SPIN_MS = 2300, SWEEP_MS = 90, TURNS = 4;
const GROUPS: Record<string, string> = {
  team: "Teams", college: "Colleges", letter: "Letters", era: "Years", draft: "Draft",
  jersey: "Jersey numbers", position: "Positions", name: "Names", surprise: "Surprise",
};
const pt = (deg: number, r: number) => [C + r * Math.sin((deg * Math.PI) / 180), C - r * Math.cos((deg * Math.PI) / 180)];
const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** A round prize wheel. The server has already chosen `landed`; spinning only shows it.
 *  Give it a new `key` for every new spin. `auto` starts without waiting for the button. With `go` the
 *  parent's button starts it (two wheels at once): `extra` ms makes it land later, and with reduced
 *  motion it shows the result at once. */
export default function PrizeWheel({ wedges, landed, auto, onLanded, go, extra = 0, quiet }: { wedges: Wedge[]; landed: number; auto?: boolean; onLanded?: () => void; go?: boolean; extra?: number; quiet?: boolean }) {
  const [state, setState] = useState<"ready" | "spinning" | "landed">("ready");
  const [sweep, setSweep] = useState<number | null>(null);
  const [rot, setRot] = useState(0);
  const spinner = useRef<SVGGElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const timers = useRef<number[]>([]);
  const seg = 360 / wedges.length;
  const ms = SPIN_MS + extra;
  const paired = go !== undefined;

  const spin = () => {
    if (state !== "ready") return;
    setState("spinning");
    const done = () => { setState("landed"); setSweep(null); onLanded?.(); };
    if (calm() && paired) done();
    else if (calm()) { // no rotation: a short highlight walks round the rim and stops on the winner
      const steps = wedges.length + landed;
      for (let i = 0; i <= steps; i++) timers.current.push(window.setTimeout(() => setSweep(i % wedges.length), i * (900 / steps || SWEEP_MS)));
      timers.current.push(window.setTimeout(done, 1000));
    } else {
      setRot(360 * TURNS - (landed + 0.5) * seg);
      timers.current.push(window.setTimeout(done, ms + 100));
    }
  };
  useEffect(() => {
    const mine = timers.current;
    if (paired) { /* the effect below starts it */ }
    else if (auto) mine.push(window.setTimeout(spin, 50));
    else button.current?.focus({ preventScroll: true });
    return () => { mine.forEach(clearTimeout); mine.length = 0; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- one spin per instance

  useEffect(() => {
    if (!go) return;
    const soon = window.setTimeout(spin, 50); // the resting wheel is painted first, so it turns
    return () => clearTimeout(soon);
  }, [go]); // eslint-disable-line react-hooks/exhaustive-deps -- spin() ignores a second start

  // a peg tick each time a new wedge passes the pointer, read from the screen so sound and motion agree
  useEffect(() => {
    if (state !== "spinning" || !rot || quiet) return;
    let raf = 0, last = -1;
    const watch = () => {
      const m = spinner.current && new DOMMatrix(getComputedStyle(spinner.current).transform);
      if (m) {
        const at = Math.floor((((Math.atan2(m.b, m.a) * 180) / Math.PI + 360) % 360) / seg);
        if (at !== last) { if (last >= 0) cue("tick"); last = at; }
      }
      raf = requestAnimationFrame(watch);
    };
    watch();
    return () => cancelAnimationFrame(raf);
  }, [state, rot, seg, quiet]);

  const win = state === "landed" ? wedges[landed] : null;
  const groups = [...new Set(wedges.map((w) => w.group))];
  return (
    <div className={`prize ${state}`}>
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} aria-hidden="true" focusable="false">
        <g ref={spinner} className="turn" style={{ transform: `rotate(${rot}deg)`, transition: rot ? `transform ${ms}ms cubic-bezier(.15,.75,.2,1.01)` : "none" }}>
          {wedges.map((w, i) => {
            const [x1, y1] = pt(i * seg, R), [x2, y2] = pt((i + 1) * seg, R);
            const lit = sweep === i || (win && i === landed);
            return (
              <g key={i} className={`wedge g-${w.group} ${i % 2 ? "alt" : ""} ${lit ? "lit" : ""} ${win && !lit ? "dim" : ""}`}>
                <path d={`M${C} ${C}L${x1} ${y1}A${R} ${R} 0 0 1 ${x2} ${y2}Z`} />
                <g transform={`rotate(${(i + 0.5) * seg - 90} ${C} ${C})`} textAnchor="end">
                  <text className="lbl" x={C + R - 12} y={C + 1}>{w.label}</text>
                  <text className="tag" x={C + R - 12} y={C + 15}>{w.tag}</text>
                </g>
              </g>
            );
          })}
          {wedges.map((_, i) => { const [x, y] = pt(i * seg, R); return <circle key={i} className="peg" cx={x} cy={y} r="5" />; })}
        </g>
        <circle cx={C} cy={C} r={R + 4} className="rim" />
        <circle cx={C} cy={C} r="30" className="hub" />
        <circle cx={C} cy={C} r="9" className="cap" />
        <path d={`M${C - 17} 0H${C + 17}L${C} 40Z`} className="pointer" />
      </svg>
      <div className="side">
        {state === "ready" && !auto && !paired && <button ref={button} type="button" className="btn spin-btn" onClick={spin}>Spin the wheel</button>}
        <p role="status" className="winner">{win && <><span className={`chip-tag g-${win.group}`}>{win.tag}</span> <strong>{win.label}</strong><span className="sr-only">. The wheel landed on: {win.full}</span></>}</p>
        <ul className="legend" aria-label="Wheel categories">
          {groups.map((g) => <li key={g}><span className={`swatch g-${g}`} />{GROUPS[g] ?? g}</li>)}
        </ul>
      </div>
    </div>
  );
}
