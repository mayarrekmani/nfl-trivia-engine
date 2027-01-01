"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type RollCall } from "@/lib/api";
import { useArcade } from "@/lib/arcade";
import { useMeta } from "@/lib/useMeta";
import { useModes } from "@/lib/useModes";
import Icon, { type IconName } from "./Icon";
import { seasonLine } from "./match/line";

interface Tile { href: string; title: string; text: string; icon: IconName; mode?: string }

const ICONS: Record<string, IconName> = {
  "/who": "user", "/roulette": "reroll", "/detective": "search", "/dreamteam": "star", "/grid": "grid",
  "/endless": "flame", "/connections": "link",
};

/** Every place to go, as large buttons in three groups. */
export default function HomeMenu() {
  const meta = useMeta();
  const has = (f: string) => !!meta?.features?.includes(f);
  const { on, progress } = useArcade();
  const modes = useModes();
  // one status line per tile that has something to say; a failed lookup just leaves the description
  const [status, setStatus] = useState<Record<string, string>>({});
  const daily = on && modes.some((m) => m.href === "/daily"), season = on && has("season"), battles = on && has("battles");
  useEffect(() => {
    const say = (href: string) => (text: string) => setStatus((s) => ({ ...s, [href]: text }));
    if (daily) api.dailyState(localStorage.getItem("nfl-trivia-daily") ?? undefined)
      .then(({ run }) => say("/daily")(!run ? "Today's run is waiting." : run.over ? `Today: ${run.score} points.` : `Run in progress: ${run.lives} of 3 lives.`), () => {});
    if (season) api.season().then((v) => say("/season")(v.season ? seasonLine(v.season) : "Start a season against the whole league."), () => {});
    if (battles) api.battles().then((v) => say("/battles")(`Stage ${v.next} of ${v.stages}`), () => {});
  }, [daily, season, battles]);

  const play: Tile[] = modes.filter((m) => m.href !== "/daily").map((m) => ({ ...m, icon: ICONS[m.href] ?? "star" }));
  const collect: Tile[] = [
    ...(has("packs") ? [{ href: "/packs", title: "Packs", text: "Spend coins and rip open new cards.", icon: "pack" as const }] : []),
    ...(has("ultimate") ? [{ href: "/collection", title: "Collection", text: "Your sticker album of player cards.", icon: "book" as const }] : []),
    ...(has("arcade") ? [{ href: "/hall", title: "Hall of Fame", text: "Trophies, records and your best runs.", icon: "trophy" as const }] : []),
  ];
  const compete: Tile[] = [
    ...modes.filter((m) => m.href === "/daily").map((m) => ({ ...m, icon: "calendar" as const })),
    ...(has("season") ? [{ href: "/season", title: "Play Season mode", text: "17 games, then the playoffs.", icon: "flag" as const }] : []),
    ...(has("battles") ? [{ href: "/battles", title: "Play Card battles", text: "Your cards against theirs.", icon: "swords" as const }] : []),
    ...(has("accounts") ? [{ href: "/leaderboard", title: "Leaderboard", text: "See who is on top.", icon: "podium" as const }] : []),
  ];

  const [roll, setRoll] = useState<RollCall | null>(null);
  const rolls = has("rollcall");
  useEffect(() => { if (rolls) api.rollcall().then(setRoll, () => {}); }, [rolls]);
  const note = (t: Tile) => {
    if (!t.mode || !progress?.rounds) return null; // to a new player everything is new
    const m = progress.modes[t.mode];
    return m ? <span className="tile-note num">Best {m.best_xp} XP</span> : <strong className="tile-note new">New!</strong>;
  };
  // `coming` placeholder tiles hold the room of modes the server has not named yet (R1115)
  const group = (id: string, title: string, tiles: Tile[], coming: number) => (tiles.length > 0 || !meta) && (
    <section className={`tiles-group go-${id}`} aria-labelledby={`g-${id}`}>
      <h2 id={`g-${id}`}>{title}</h2>
      <ul className="tiles">
        {tiles.map((t) => (
          <li key={t.href}>
            <Link href={t.href} className="tile" prefetch={false}>
              <span className="tile-icon"><Icon name={t.icon} /></span>
              <span className="tile-title">{t.title}</span>
              <span className="tile-text">{status[t.href] ?? t.text}</span>
              {note(t)}
            </Link>
          </li>
        ))}
        {!meta && Array.from({ length: coming }, (_, i) => <li key={i} className="skel tile-wait" aria-hidden="true" />)}
      </ul>
    </section>
  );
  return (
    <>
      {/* held open until the server answers, so the tiles below do not jump */}
      {(!meta || rolls) && (
        <div className="rc-hold">
          {roll && (
            <Link href="/rollcall" className="rc-card" prefetch={false}>
              <h2>Today&apos;s Roll Call</h2>
              <span>{roll.title}. {roll.total} names, {Math.round(roll.seconds / 60)} minutes.</span>
              <strong className="num">{roll.status === "new" ? "Not played yet" : roll.status === "running" ? "The clock is running" : `You found ${roll.found} of ${roll.total}`}</strong>
            </Link>
          )}
        </div>
      )}
      {group("play", "Play", play, 5)}
      {group("collect", "Collect", collect, 3)}
      {group("compete", "Compete", compete, 4)}
      {/* below the groups, so no tile moves when the rest arrive */}
      <p role="status" className="muted">{meta ? "" : "Waking up the game server. More modes appear here in up to a minute."}</p>
    </>
  );
}
