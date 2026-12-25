"use client";
import { useEffect, useState } from "react";
import { api } from "./api";
import { useMeta } from "./useMeta";

export interface Status { coins: number | null; waiting: number; daily: "ready" | "playing" | "done" | null }

/** The player's wallet and daily run, read again after a navigation, a reward or a purchase. */
export function useStatus(path: string, reward: unknown): Status {
  const features = useMeta()?.features;
  const packs = !!features?.includes("packs"), daily = !!features?.includes("daily");
  const [status, setStatus] = useState<Status>({ coins: null, waiting: 0, daily: null });
  const [wallet, setWallet] = useState(0);
  useEffect(() => {
    const spent = () => setWallet((n) => n + 1);
    window.addEventListener("wallet", spent);
    window.addEventListener("account", spent);
    return () => { window.removeEventListener("wallet", spent); window.removeEventListener("account", spent); };
  }, []);
  useEffect(() => {
    // a failed read just keeps what is shown
    if (packs) api.shop().then((s) => setStatus((v) => ({ ...v, coins: s.coins, waiting: s.waiting?.length ?? 0 })), () => {});
    if (daily) api.dailyState(localStorage.getItem("nfl-trivia-daily") ?? undefined)
      .then(({ run }) => setStatus((v) => ({ ...v, daily: !run ? "ready" : run.over ? "done" : "playing" })), () => {});
  }, [packs, daily, path, reward, wallet]);
  return status;
}
