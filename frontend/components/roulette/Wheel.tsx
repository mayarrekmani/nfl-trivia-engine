"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { cue } from "@/lib/sound";
import { loadCategories, loadTeams } from "./data";
import "./roulette.css";

interface Face { id: string; label: string; name: string }
const SIZE = 400, C = SIZE / 2, R = C - 6, SPIN_MS = 2200;
const pt = (deg: number, r: number) => [C + r * Math.sin((deg * Math.PI) / 180), C - r * Math.cos((deg * Math.PI) / 180)];

/** One wheel. It already knows where it lands (the server chose); spinning only reveals it. Calls onLanded(name) once. */
export default function Wheel({ kind, value, onLanded }: { kind: "team" | "category"; value: string; onLanded: (name: string) => void }) {
  const [faces, setFaces] = useState<Face[] | null>(null);
  const [rot, setRot] = useState(0);
  const [done, setDone] = useState(false);
  const spinner = useRef<SVGGElement>(null);

  useEffect(() => {
    const load = kind === "team" ? loadTeams() : loadCategories().then((c) => c.map((x) => ({ id: x.key, label: x.label, name: x.label })));
    load.then(setFaces, () => setFaces([])); // wheel faces are decoration: without them the wheel shows the result alone
  }, [kind]);

  const list = useMemo(() => {
    if (!faces) return null;
    return faces.some((f) => f.id === value) ? faces : [...faces, { id: value, label: value, name: value }];
  }, [faces, value]);

  useEffect(() => {
    if (!list) return;
    const i = list.findIndex((f) => f.id === value), seg = 360 / list.length;
    const target = -(i + 0.5) * seg;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const t = setTimeout(() => { setRot(reduced ? target : 360 * 5 + target); }, 50);
    const end = setTimeout(() => { setDone(true); onLanded(list[i].name); }, reduced ? 120 : SPIN_MS + 100);
    return () => { clearTimeout(t); clearTimeout(end); };
  }, [list, value]); // eslint-disable-line react-hooks/exhaustive-deps -- onLanded fires once per wheel instance

  const n = list?.length ?? 0, seg = 360 / (n || 1);

  // A tick each time a new segment passes the pointer, read from what is on screen, so sound and motion agree.
  useEffect(() => {
    if (done || !rot || !n) return;
    let raf = 0, last = -1;
    const watch = () => {
      const m = spinner.current && new DOMMatrix(getComputedStyle(spinner.current).transform);
      if (m) {
        const at = Math.floor((((Math.atan2(m.b, m.a) * 180) / Math.PI + 360) % 360) / (360 / n));
        if (at !== last) { if (last >= 0) cue("tick"); last = at; }
      }
      raf = requestAnimationFrame(watch);
    };
    watch();
    return () => cancelAnimationFrame(raf);
  }, [rot, done, n]);
  return (
    <div className={`r-wheel ${done ? "landed" : ""}`} aria-busy={!done}>
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} aria-hidden="true" focusable="false">
        <g ref={spinner} style={{ transform: `rotate(${rot}deg)`, transformOrigin: "50% 50%", transition: `transform ${SPIN_MS}ms cubic-bezier(.17,.72,.24,1.02)` }}>
          <circle cx={C} cy={C} r={R} className="seg0" />
          {list?.map((f, i) => {
            const [x1, y1] = pt(i * seg, R), [x2, y2] = pt((i + 1) * seg, R);
            return (
              <g key={f.id}>
                <path d={`M${C} ${C}L${x1} ${y1}A${R} ${R} 0 0 1 ${x2} ${y2}Z`} className={i % 2 ? "seg1" : "seg0"} />
                <text x={C + R - 26} y={C} className={`lbl ${f.id === value && done ? "hit" : ""}`} transform={`rotate(${(i + 0.5) * seg - 90} ${C} ${C})`} textAnchor="end" dominantBaseline="central">{f.label}</text>
              </g>
            );
          })}
        </g>
        <circle cx={C} cy={C} r={R} className="rim" />
        <circle cx={C} cy={C} r="14" className="hub" />
        <path d={`M${C - 13} -14H${C + 13}L${C} 18Z`} className="pointer" />
      </svg>
    </div>
  );
}
