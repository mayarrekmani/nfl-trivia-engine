"use client";
import { useEffect, useRef, useState } from "react";
import { cue } from "@/lib/sound";

const CHECKS: [number, string][] = [[120, "2 minutes left"], [60, "1 minute left"], [30, "30 seconds left"]];
const text = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** The Roll Call clock (R1132): a ring and a bar, green, then amber, then red. It only shows the
 *  server's deadline; `onExpire` is dropped if the server moves the deadline first. */
export default function RollClock({ endsAt, offsetMs, seconds, onExpire }: { endsAt: string; offsetMs: number; seconds: number; onExpire: () => void }) {
  const end = Date.parse(endsAt);
  const [left, setLeft] = useState(() => Math.max(0, Math.ceil((end - Date.now() - offsetMs) / 1000)));
  const [check, setCheck] = useState("");
  const last = useRef(left);
  const expire = useRef(onExpire);
  useEffect(() => { expire.current = onExpire; });

  useEffect(() => {
    let zero = 0;
    const tick = () => {
      const now = Math.max(0, Math.ceil((end - Date.now() - offsetMs) / 1000)), before = last.current;
      last.current = now;
      setLeft(now);
      const passed = CHECKS.filter(([at]) => before > at && now <= at).pop(); // a tab coming back may have missed several
      if (passed) { setCheck(passed[1]); cue("warning", true); }
      if (now < before && now > 0 && now <= 10) cue("heart", true);
      // a moment after zero, so a name sent on the last second still lands
      if (now === 0 && !zero) zero = window.setTimeout(() => expire.current(), 700);
    };
    tick();
    const id = setInterval(tick, 200);
    return () => { clearInterval(id); clearTimeout(zero); };
  }, [end, offsetMs]);
  useEffect(() => {
    if (!check) return;
    const id = setTimeout(() => setCheck(""), 3500);
    return () => clearTimeout(id);
  }, [check]);

  const part = Math.min(1, left / seconds);
  return (
    <div className={`rc-clock ${left <= 30 ? "red" : left <= 120 ? "amber" : "green"}`}>
      <div className="rc-ring">
        <svg viewBox="0 0 120 120" aria-hidden="true">
          <circle className="rail" cx="60" cy="60" r="52" />
          <circle className="run" cx="60" cy="60" r="52" pathLength="100" strokeDasharray={`${part * 100} 100`} transform="rotate(-90 60 60)" />
        </svg>
        <span className="num" role="timer" aria-label="Time left">{text(left)}</span>
      </div>
      <span className="rc-bar" aria-hidden="true"><span style={{ width: `${part * 100}%` }} /></span>
      <p role="status" className="rc-check">{check}</p>
      {left <= 30 && <div className="rc-glow" aria-hidden="true" />}
    </div>
  );
}
