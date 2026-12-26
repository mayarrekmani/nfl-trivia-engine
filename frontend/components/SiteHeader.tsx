"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { remember, signedIn } from "@/lib/account";
import { api, ApiError } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import { useModes } from "@/lib/useModes";
import Icon from "./Icon";
import { cue, hapticsOff, isMuted, setHapticsOff, setMuted } from "@/lib/sound";
import Wordmark from "./Wordmark";

export default function SiteHeader() {
  const path = usePathname();
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);
  const features = useMeta()?.features ?? [];
  const accounts = features.includes("accounts");
  const has = (f: string) => features.includes(f);
  const modes = useModes();
  const groups = [
    { title: "Play", links: modes.filter((m) => m.href !== "/daily") },
    { title: "Collect", links: [
      ...(has("packs") ? [{ href: "/packs", title: "Packs" }] : []),
      ...(has("ultimate") ? [{ href: "/collection", title: "Collection" }] : []),
      { href: "/hall", title: has("arcade") ? "Hall of Fame" : "History" },
    ] },
    { title: "Compete", links: [
      ...modes.filter((m) => m.href === "/daily"),
      ...(has("season") ? [{ href: "/season", title: "Season" }] : has("squad") ? [{ href: "/season", title: "Squad" }] : []),
      ...(has("rollcall") ? [{ href: "/rollcall", title: "Roll Call" }] : []),
      ...(has("battles") ? [{ href: "/battles", title: "Battles" }] : []),
      ...(accounts ? [{ href: "/leaderboard", title: "Leaderboard" }] : []),
    ] },
  ].filter((g) => g.links.length > 0);
  const [noBuzz, setNoBuzz] = useState(false);
  useEffect(() => { setNoBuzz(hapticsOff()); }, []); // eslint-disable-line react-hooks/set-state-in-effect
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
  const link = (l: { href: string; title: string }) => <Link key={l.href} href={l.href} aria-current={path === l.href ? "page" : undefined}>{l.title}</Link>;
  const account = accounts && link({ href: "/account", title: "Account" });
  const buzz = (
    <button type="button" className="nav-toggle" aria-pressed={!noBuzz} onClick={() => { setHapticsOff(!noBuzz); setNoBuzz(!noBuzz); }}>Vibrate: {noBuzz ? "off" : "on"}</button>
  );
  // Escape or focus leaving closes an open list
  const close = (e: React.KeyboardEvent<HTMLDetailsElement> | React.FocusEvent<HTMLDetailsElement>) => {
    const d = e.currentTarget;
    if ("key" in e) { if (e.key === "Escape" && d.open) { d.open = false; d.querySelector("summary")?.focus(); } }
    else if (e.relatedTarget && !d.contains(e.relatedTarget as Node)) d.open = false;
  };
  return (
    <header className="bar">
      <div className="wrap">
        <Link href="/" className="brand"><Wordmark size={28} /></Link>
        <nav aria-label="Main" className="nav nav-wide" key={`w${path}`}>
          {groups.map((g) => (
            <details key={g.title} name="nav" className="navgroup" onKeyDown={close} onBlur={close}>
              <summary className={`navbtn${g.links.some((l) => l.href === path) ? " here" : ""}`}>{g.title}</summary>
              <div className="navlist">{g.links.map(link)}</div>
            </details>
          ))}
          {account}
        </nav>
        <details className="menu" key={path} onKeyDown={close}>
          <summary className="navbtn"><Icon name="menu" />Menu</summary>
          <nav aria-label="Menu" className="nav navlist">
            {groups.map((g) => <div key={g.title} role="group" aria-label={g.title}><p className="navhead" aria-hidden="true">{g.title}</p>{g.links.map(link)}</div>)}
            {account}
            {buzz}
          </nav>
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
