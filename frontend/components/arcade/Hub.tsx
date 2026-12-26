"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { PLAY } from "@/lib/brand";
import { useArcade } from "@/lib/arcade";
import Countdown from "../Countdown";
import { useModes } from "@/lib/useModes";
import { useMeta } from "@/lib/useMeta";
import DifficultyPicker from "../DifficultyPicker";
import { giftText } from "./Gifts";
import Quests from "./Quests";
import Today from "./Today";
import XpBar from "./XpBar";
import ButtonLink from "@/components/ButtonLink";

/** The arcade part of the home page; nothing while the arcade is off. */
export default function Hub({ children }: { children?: React.ReactNode }) {
  const { on, progress: p } = useArcade();
  const modes = useModes();
  const router = useRouter();
  const meta = useMeta();
  const quests = meta?.features?.includes("quests");
  const [recent, setRecent] = useState<string[]>([]);
  const [reset, setReset] = useState<number | null>(null); // seconds to the daily reset, from the server
  const hasDaily = modes.some((m) => m.href === "/daily");
  useEffect(() => { if (on && hasDaily) api.dailyState().then((s) => setReset(s.seconds_to_next), () => {}); }, [on, hasDaily]);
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
  const daily = modes.some((m) => m.href === "/daily");
  const best = Math.max(0, ...Object.values(p?.modes ?? {}).map((m) => m.best_xp));
  return (
    <>
    <div className={`quick-row${daily ? " two" : ""}`}>
      <section className="card hub quick" aria-label="Quick start">
        <button type="button" className="btn play-random" onClick={() => router.push(PLAY)}>{p?.rounds ? "Continue playing" : "Play"}</button>
        <p>{p && !p.rounds && <strong>Start here: </strong>}An Endless run: three lives, and every right answer pays XP and coins.</p>
        <DifficultyPicker />
        {starter && <div className="row"><p>{!!p?.rounds && <strong>Next goal: </strong>}A free Starter pack is waiting.</p><ButtonLink href="/packs">Open your first pack!</ButtonLink></div>}
      </section>
      {daily && (
        <section className="card hub" aria-labelledby="ultimate-h">
          <h2 id="ultimate-h">Ultimate Run</h2>
          <p>Once a day, the same Hard run for everyone. The top three each win an Ultimate pack.</p>
          {reset !== null && <Countdown seconds={reset} label="Resets in" />}
          <ButtonLink href="/daily">Open today&apos;s run</ButtonLink>
        </section>
      )}
    </div>
    {children}
    {p && (
      <section className="card hub" aria-label="Your game">
        <h2>Level {p.level}, {p.title}</h2>
        <XpBar p={p} />
        {p.level_need > 0 && <p className="num">{p.level_need - p.level_xp} XP to level {p.level + 1}.{p.next_gift ? ` Next reward: ${giftText(p.next_gift)}.` : ""}</p>}
        {!!p.unclaimed?.length && (
          <div><button type="button" className="btn" onClick={() => window.dispatchEvent(new CustomEvent("gifts", { detail: { gifts: p.unclaimed } }))}>
            Claim {p.unclaimed.length === 1 ? "your level reward" : `${p.unclaimed.length} level rewards`}
          </button></div>
        )}
        <Today />
        <details>
          <summary>Stats and quests</summary>
          <dl className="hub-stats num">
            <div><dt>Day streak</dt><dd>{p.day_streak}</dd></div>
            <div><dt>Longest day streak</dt><dd>{p.best_day_streak ?? p.day_streak}</dd></div>
            <div><dt>Days played</dt><dd>{p.days_played ?? 0}</dd></div>
            <div><dt>Streak freezes</dt><dd>{p.freezes}</dd></div>
            <div><dt>Best round</dt><dd>{best} XP</dd></div>
            <div><dt>Best run</dt><dd>{p.best_streak}</dd></div>
          </dl>
          <p className="small muted">A day counts when you finish a round. A freeze covers one missed day. Missing days removes nothing you earned: level, coins, cards and records stay.</p>
          {p.quests && p.quests.length > 0 && (<><h2>Quests</h2><Quests quests={p.quests} /></>)}
          {recent.length > 0 && <div className="row"><p>Latest achievements: {recent.join(", ")}.</p><ButtonLink href="/profile">Trophy case</ButtonLink></div>}
        </details>
      </section>
    )}
    </>
  );
}
