"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useArcade } from "@/lib/arcade";
import { useStatus } from "@/lib/useStatus";
import Icon from "../Icon";

/** Coins, the daily run and waiting packs, on every screen. Each shows only when its feature is on. */
export default function HudStatus() {
  const { coins, daily, waiting } = useStatus(usePathname(), useArcade().reward);
  return (
    <>
      {coins !== null && <Link prefetch={false} href="/packs" className="hud-stat num"><Icon name="coin" /> {coins}<span className="sr-only"> coins</span></Link>}
      {daily && <Link prefetch={false} href="/daily" className={`hud-stat hud-daily ${daily}`}><Icon name={daily === "done" ? "check" : "calendar"} /> Daily <span>{daily}</span></Link>}
      {waiting > 0 && <Link prefetch={false} href="/packs" className="hud-stat hud-packs num"><Icon name="pack" /> {waiting}<span className="sr-only">{waiting === 1 ? " pack" : " packs"} waiting</span></Link>}
    </>
  );
}
