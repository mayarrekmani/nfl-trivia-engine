"use client";
import { useEffect, useState } from "react";

const two = (n: number) => String(n).padStart(2, "0");

/** Time until the next daily puzzle. */
export default function Countdown({ seconds, label = "Next daily in" }: { seconds: number; label?: string }) {
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    const end = Date.now() + seconds * 1000;
    const id = setInterval(() => setLeft(Math.max(0, Math.round((end - Date.now()) / 1000))), 1000);
    return () => clearInterval(id);
  }, [seconds]);
  return (
    <p className="muted">
      {left ? <>{label} <span className="num">{Math.floor(left / 3600)}:{two(Math.floor(left / 60) % 60)}:{two(left % 60)}</span></> : "A new daily is ready. Reload the page."}
    </p>
  );
}
