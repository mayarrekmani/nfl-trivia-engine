"use client";
import { useEffect, useState } from "react";
import { useArcade } from "@/lib/arcade";
import { api, type Today as View } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import Icon from "../Icon";
import Bests from "./Bests";

/** Today's three goals and the player's records, on the hub. */
export default function Today() {
  const on = useMeta()?.features?.includes("packs");
  const reward = useArcade().reward;
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (on) api.today().then(setView, () => {}); }, [on, reward]); // a failed read hides the card
  if (!view) return null;
  const claim = async (key: string) => {
    setBusy(true); setError("");
    try { setView(await api.claimGoal(key)); } catch { setError("That claim did not go through. Reload and try again."); }
    setBusy(false);
  };
  return (
    <section className="card hub" aria-labelledby="today-h">
      <h2 id="today-h">Today&apos;s goals</h2>
      <ul className="goals">
        {view.goals.map((g) => (
          <li key={g.key}>
            <span>{g.title}</span>
            <progress max={g.goal} value={g.value} aria-label={g.title} />
            <span className="num small">{g.value}/{g.goal}</span>
            {g.claimed ? <span className="badge"><Icon name="check" /> Claimed</span>
              : g.value >= g.goal ? <button type="button" className="btn" disabled={busy} onClick={() => void claim(g.key)}>Claim {g.coins} coins</button>
              : <span className="small muted num">{g.coins} coins</span>}
          </li>
        ))}
      </ul>
      <p role="status" className="small">{error}</p>
      {view.streak > 0 && <p>{view.played_today ? `Day streak: ${view.streak}. Today counts.` : `Day streak: ${view.streak}. Any finished round today keeps it going.`}</p>}
      <p className="small muted">New goals arrive at midnight, New York time.</p>
      <h2>Your records</h2>
      <Bests today={view} />
    </section>
  );
}
