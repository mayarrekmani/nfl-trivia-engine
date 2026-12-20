"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { modes } from "@/lib/copy";
import Icon from "./Icon";

const links = [...modes.map((m) => ({ href: m.href, title: m.title })), { href: "/history", title: "History" }];

export default function SiteHeader() {
  const path = usePathname();
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);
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
        <Link href="/" className="brand">NFL Trivia Engine</Link>
        <div className="nav-wide">{nav}</div>
        <details className="menu" key={path}>
          <summary className="navbtn"><Icon name="menu" />Menu</summary>
          {nav}
        </details>
        <button type="button" className="iconbtn" onClick={toggle} aria-label="Dark theme" aria-pressed={theme === "dark"}>
          <Icon name={theme === "dark" ? "moon" : "sun"} />
        </button>
      </div>
    </header>
  );
}
