"use client";
import { useEffect, useState } from "react";
import { useArcade } from "@/lib/arcade";
import { useMeta } from "@/lib/useMeta";
import Icon from "../Icon";
import RewardsHelp from "../RewardsHelp";
import XpBar from "./XpBar";
import { giftText } from "./Gifts";
import ButtonLink from "@/components/ButtonLink";

/** Counts up to `to`; reduced motion shows the total at once. */
function useCountUp(to: number) {
  const [n, setN] = useState(0);
  useEffect(() => {
    const ms = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 600;
    let raf = 0;
    const t0 = performance.now();
    const step = (t: number) => {
      const k = ms ? Math.min(1, Math.max(0, (t - t0) / ms)) : 1;
      setN(Math.round(to * k));
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [to]);
  return n;
}

/** The reward part of an end-of-round screen. Empty until the server has paid this round. */
export default function RewardSlot({ id }: { id?: string }) {
  const { reward } = useArcade();
  const mine = reward && reward.challenge_id === id ? reward : null;
  const xp = useCountUp(mine?.xp ?? 0);
  const coins = useCountUp(mine?.coins ?? 0);
  const hasAvatar = useMeta()?.features?.includes("avatar");
  if (!mine) return null;
  const p = mine.progress;
  return (
    <div className="reward" data-testid="reward">
      <p className="reward-xp num">+{xp} XP{!!mine.coins && <span className="reward-coins"> <Icon name="coin" /> +{coins} coins</span>}</p>
      <p className="small num">
        This round: {mine.correct} correct, {mine.points ?? 0} points. {p.streak > 0 ? `Streak ${p.streak}.` : "Streak reset."}
        {mine.day_up ? ` Day streak ${p.day_streak}.` : ""}
        {mine.correct > 0 && !mine.xp ? " This mode's daily XP is used up, so it pays again tomorrow." : ""}
      </p>
      <XpBar p={p} />
      {p.rounds === 1 && (
        <p className="earned">
          Your first reward: XP raises your level, and coins buy player card packs.{" "}
          <ButtonLink variant="quiet" href="/">Back to the hub for your next goal</ButtonLink>
        </p>
      )}
      <p className="small">
        Level {p.level}, {p.title}. {p.level_need ? `${p.level_need - p.level_xp} XP to level ${p.level + 1}${p.next_gift ? ` and ${giftText(p.next_gift)}` : ""}.` : "Top level."}
        {hasAvatar && p.next_unlock ? ` New mascot part at level ${p.next_unlock}.` : ""}
        {p.streak > 1 ? ` ${p.streak} in a row, next round pays x${p.multiplier.toFixed(1)}.` : ""}
      </p>
      {mine.achievements?.map((t) => <p key={t} className="earned"><Icon name="trophy" /> Achievement: {t}</p>)}
      {mine.quests?.map((t) => <p key={t} className="earned"><Icon name="check" /> Quest done: {t}</p>)}
      {mine.streak_pack && <p className="card-bonus">STREAK SURPRISE: a free {mine.streak_pack} pack is waiting. <ButtonLink variant="quiet" href="/packs">Open it</ButtonLink></p>}
      {mine.card_bonus?.map((b) => (
        <p key={b.player} className="card-bonus">CARD BONUS: {b.player}, {b.rarity} +{b.xp} XP</p>
      ))}
      {mine.coins_total != null && !!mine.pack_price && (
        <p className="small">
          {mine.coins_total >= mine.pack_price ? "You can open a Standard pack." : `${mine.coins_total} / ${mine.pack_price} coins to a Standard pack.`}{" "}
          <ButtonLink variant="quiet" href="/packs">Packs</ButtonLink>
        </p>
      )}
      {mine.collection && mine.collection.total > 0 && <p className="small num">Collection: {mine.collection.owned} of {mine.collection.total} cards.</p>}
      <RewardsHelp />
    </div>
  );
}
