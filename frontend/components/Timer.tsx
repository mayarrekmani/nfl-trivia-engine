"use client";
import { useEffect, useRef, useState } from "react";
import Icon from "./Icon";
import { cue } from "@/lib/sound";

const fmt = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** Counts down to `endsAt` using the server clock offset (offsetMs = server_now - client now). Calls onExpire once. */
export default function Timer({ startsAt, endsAt, offsetMs, onExpire }: { startsAt: string; endsAt: string; offsetMs: number; onExpire?: () => void }) {
  const [now, setNow] = useState(() => Date.now() + offsetMs);
  const fired = useRef(false);
  const expire = useRef(onExpire);
  useEffect(() => { expire.current = onExpire; });
  const start = Date.parse(startsAt), end = Date.parse(endsAt);

  useEffect(() => {
    fired.current = false;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    const tick = () => {
      const t = Date.now() + offsetMs;
      setNow(reduced ? Math.floor(t / 1000) * 1000 : t);
      if (t >= end) { if (!fired.current) { fired.current = true; expire.current?.(); } return; }
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => cancelAnimationFrame(raf);
  }, [end, offsetMs]);

  const waiting = now < start;
  const left = Math.max(0, Math.ceil((end - now) / 1000));
  const done = now >= end;
  const pct = waiting ? 100 : Math.max(0, Math.min(100, ((end - now) / (end - start)) * 100));
  const hurry = !waiting && !done && left === 10;
  useEffect(() => { if (hurry) cue("warning"); }, [hurry]);
  const spoken = done ? "Time" : left === 30 || left === 10 ? `${left} seconds left` : null;

  return (
    <div className={`timer ${left <= 10 && !waiting ? "low" : ""}`}>
      <span className="t num" aria-hidden="true">
        {left <= 10 && !waiting && <Icon name="clock" />}
        {waiting ? `Starts in ${Math.ceil((start - now) / 1000)}` : done ? "Time" : fmt(left)}
      </span>
      <span className="sr-only" role="status" aria-live="polite">{spoken}</span>
      <span className="track" aria-hidden="true"><span className="fill" style={{ display: "block", width: `${pct}%` }} /></span>
    </div>
  );
}
