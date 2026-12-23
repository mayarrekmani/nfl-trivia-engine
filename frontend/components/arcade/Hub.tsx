"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useArcade } from "@/lib/arcade";
import { useModes } from "@/lib/useModes";
import { useMeta } from "@/lib/useMeta";
import DifficultyPicker from "../DifficultyPicker";
import { seasonLine } from "../match/line";
import Quests from "./Quests";
import XpBar from "./XpBar";

const RANDOM = ["/who", "/roulette", "/detective", "/grid"];

/** The arcade part of the home page; nothing while the arcade is off. */
export default function Hub() {
  const { on, progress: p } = useArcade();
  const modes = useModes();
  const router = useRouter();
  const [daily, setDaily] = useState<number | null>(null); // rounds done today
  const hasDaily = modes.some((m) => m.href === "/daily");
  useEffect(() => {
    if (!on || !hasDaily) return;
    api.dailyState(localStorage.getItem("nfl-trivia-daily") ?? undefined)
      .then((d) => setDaily(d.rounds.filter((r) => r.done).length), () => {});
  }, [on, hasDaily]);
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
  const hasSeason = !!meta?.features?.includes("season");
  const [season, setSeason] = useState("");
  useEffect(() => {
    if (!on || !hasSeason) return;
    api.season().then((v) => setSeason(v.season ? seasonLine(v.season) : "Start a season against the whole league."), () => {});
  }, [on, hasSeason]);
  const hasBattles = !!meta?.features?.includes("battles");
  const [stage, setStage] = useState("");
  useEffect(() => {
    if (!on || !hasBattles) return;
    api.battles().then((v) => setStage(`Stage ${v.next} of ${v.stages}`), () => {});
  }, [on, hasBattles]);
  // space is held while the server answers, so the mode list below does not jump (layout shift)
  if (!on) return meta === null || meta.features?.includes("arcade") ? <div className="hub-loading" aria-hidden="true" /> : null;
  const playable = modes.filter((m) => RANDOM.includes(m.href));
  const best = Math.max(0, ...Object.values(p?.modes ?? {}).map((m) => m.best_xp));
  const play = async () => {
    const d = await api.level();
    // a first visit starts on the photo round, the quickest first reward
    const m = p?.rounds ? playable[Math.floor(Math.random() * playable.length)] : playable[0];
    router.push(`${m.href}?play=${d || (p && p.level > 2) ? "on" : "new"}`);
  };
  return (
    <section className={p ? "card hub" : "card hub hub-loading"} aria-label="Your game">
      <button type="button" className="btn play-random" onClick={play}>Play random</button>
      <DifficultyPicker />
      {starter && <p><Link href="/packs">Open your first pack!</Link> A free Starter pack is waiting.</p>}
      {hasSeason && season && <p><Link href="/season">Play Season mode</Link>: {season}</p>}
      {hasBattles && stage && <p><Link href="/battles">Play Card battles</Link>: {stage}</p>}
      {daily !== null && (
        <p><Link href="/daily">Daily Challenge</Link>: {daily} of 3 rounds done today.</p>
      )}
      {p && (
        <>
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
        </>
      )}
    </section>
  );
}
