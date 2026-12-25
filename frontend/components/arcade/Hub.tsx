"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useArcade } from "@/lib/arcade";
import { useModes } from "@/lib/useModes";
import { useMeta } from "@/lib/useMeta";
import DifficultyPicker from "../DifficultyPicker";
import Quests from "./Quests";
import Today from "./Today";
import XpBar from "./XpBar";

const RANDOM = ["/who", "/roulette", "/detective", "/grid"];

/** The arcade part of the home page; nothing while the arcade is off. */
export default function Hub({ children }: { children?: React.ReactNode }) {
  const { on, progress: p } = useArcade();
  const modes = useModes();
  const router = useRouter();
  const meta = useMeta();
  const quests = meta?.features?.includes("quests");
  const [recent, setRecent] = useState<string[]>([]);
  useEffect(() => {
    if (!on || !quests) return;
    api.trophies().then((all) => setRecent(all.filter((a) => a.earned)
      .sort((a, b) => b.earned!.localeCompare(a.earned!)).slice(0, 3).map((a) => a.title)), () => {});
  }, [on, quests]);
  const packs = !!meta?.features?.includes("packs");
  const [starter, setStarter] = useState(false);
  useEffect(() => {
    if (!on || !packs) return;
    api.shop().then((s) => setStarter(!!s.waiting?.some((w) => w.id === "starter")), () => {});
  }, [on, packs]);
  // same shape as below, so the places are not remounted; space is held so no tile moves under a tap
  if (!on) return <>{!meta || meta.features?.includes("arcade") ? <div className="quick-wait" aria-hidden="true" /> : null}{children}</>;
  const playable = modes.filter((m) => RANDOM.includes(m.href));
  const best = Math.max(0, ...Object.values(p?.modes ?? {}).map((m) => m.best_xp));
  const play = async () => {
    const d = await api.level();
    // a first visit starts on the photo round, the quickest first reward
    const m = p?.rounds ? playable[Math.floor(Math.random() * playable.length)] : playable[0];
    router.push(`${m.href}?play=${d || (p && p.level > 2) ? "on" : "new"}`);
  };
  return (
    <>
    <section className="card hub quick" aria-label="Quick start">
      <button type="button" className="btn play-random" onClick={play}>{p?.rounds ? "Continue playing" : "Play"}</button>
      {p && !p.rounds && <p><strong>Start here:</strong> one Easy round, about a minute. It pays XP and coins.</p>}
      <DifficultyPicker />
      {starter && <p>{!!p?.rounds && <strong>Next goal: </strong>}<Link href="/packs">Open your first pack!</Link> A free Starter pack is waiting.</p>}
    </section>
    {children}
    <Today />
    {p && (
      <section className="card hub" aria-label="Your game">
          <h2>Level {p.level}, {p.title}</h2>
          <XpBar p={p} />
          <dl className="hub-stats num">
            <div><dt>Day streak</dt><dd>{p.day_streak}</dd></div>
            <div><dt>Streak freezes</dt><dd>{p.freezes}</dd></div>
            <div><dt>Best round</dt><dd>{best} XP</dd></div>
            <div><dt>Best run</dt><dd>{p.best_streak}</dd></div>
          </dl>
          {p.quests && p.quests.length > 0 && (<><h2>Quests</h2><Quests quests={p.quests} /></>)}
          {recent.length > 0 && <p>Latest achievements: {recent.join(", ")}. <Link href="/profile">Trophy case</Link></p>}
      </section>
    )}
    </>
  );
}
