"use client";
import Link from "next/link";
import { useMeta } from "@/lib/useMeta";
import { useModes } from "@/lib/useModes";
import { useArcade } from "@/lib/arcade";

export default function ModeList() {
  const awake = useMeta() !== null;
  const { progress } = useArcade();
  const note = (mode: string) => {
    if (!progress) return null;
    const m = progress.modes[mode];
    return <p className="small">{m ? `Best round: ${m.best_xp} XP` : <strong className="chip">New!</strong>}</p>;
  };
  return (
    <>
    <ul className="modes">
      {useModes().map((m) => (
        <li key={m.href}>
          <Link href={m.href}><div className="card"><h2>{m.title}</h2><p className="muted">{m.text}</p>{note(m.mode)}<span className="chip" style={{ alignSelf: "flex-start" }}>Play</span></div></Link>
        </li>
      ))}
    </ul>
    {/* below the list, so no mode moves when the rest arrive */}
    <p role="status" className="muted">{awake ? "" : "Waking up the game server. More modes appear here in up to a minute."}</p>
    </>
  );
}
