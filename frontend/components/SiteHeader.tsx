"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { remember, signedIn } from "@/lib/account";
import { api, ApiError } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import { useModes } from "@/lib/useModes";
import Icon from "./Icon";
import { cue, isMuted, setMuted } from "@/lib/sound";
import Wordmark from "./Wordmark";

export default function SiteHeader() {
  const path = usePathname();
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);
  const features = useMeta()?.features ?? [];
  const accounts = features.includes("accounts");
  const links = [
    ...useModes(),
    { href: "/history", title: "History" },
    ...(features.includes("arcade") ? [{ href: "/hall", title: "Hall of Fame" }] : []),
    ...(features.includes("ultimate") ? [{ href: "/ultimate", title: "Ultimate" }, { href: "/collection", title: "Collection" }] : []),
    ...(features.includes("packs") ? [{ href: "/packs", title: "Packs" }] : []),
    ...(features.includes("squad") ? [{ href: "/squad", title: "Squad" }] : []),
    ...(features.includes("season") ? [{ href: "/season", title: "Season" }] : []),
    ...(features.includes("battles") ? [{ href: "/battles", title: "Battles" }] : []),
    ...(features.includes("cards") ? [{ href: "/cards", title: "Cards" }] : []),
    ...(accounts ? [{ href: "/leaderboard", title: "Leaderboard" }, { href: "/account", title: "Account" }] : []),
  ];
  const [muted, setMute] = useState(false);
  useEffect(() => { setMute(isMuted()); }, []); // eslint-disable-line react-hooks/set-state-in-effect
  useEffect(() => { // a sign-in that ended elsewhere or expired must not look signed in
    if (signedIn()) api.me().catch((e) => { if (e instanceof ApiError && e.status === 401) remember(null); });
  }, []);
  const toggleSound = () => { setMuted(!muted); setMute(!muted); if (muted) cue("correct"); };
  useEffect(() => {
    const t = document.documentElement.dataset.theme;
    setTheme(t === "light" || t === "dark" ? t : matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); // eslint-disable-line react-hooks/set-state-in-effect
  }, []);
  const toggle = () => {
    const n = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = n;
    try { localStorage.setItem("theme", n); } catch { /* private mode: theme just won't persist */ }
    setTheme(n);
  };
  const nav = (
    <nav aria-label="Modes" className="nav">
      {links.map((l) => <Link key={l.href} href={l.href} aria-current={path === l.href ? "page" : undefined}>{l.title}</Link>)}
    </nav>
  );
  return (
    <header className="bar">
      <div className="wrap">
        <Link href="/" className="brand"><Wordmark size={28} /></Link>
        <div className="nav-wide">{nav}</div>
        <details className="menu" key={path}>
          <summary className="navbtn"><Icon name="menu" />Menu</summary>
          {nav}
        </details>
        <button type="button" className="iconbtn" onClick={toggleSound} aria-label="Sound" aria-pressed={!muted}>
          <Icon name={muted ? "mute" : "sound"} />
        </button>
        <button type="button" className="iconbtn" onClick={toggle} aria-label="Dark theme" aria-pressed={theme === "dark"}>
          <Icon name={theme === "dark" ? "moon" : "sun"} />
        </button>
      </div>
    </header>
  );
}
