"use client";
// The arcade's one piece of shared state: progress and the newest reward, fed by events from api.ts.
import { useSyncExternalStore } from "react";
import { api, type Progress, type Reward } from "./api";
import { cue } from "./sound";

export type Paid = Reward & { challenge_id: string };
interface State { on: boolean; progress: Progress | null; reward: Paid | null }

const EMPTY: State = { on: false, progress: null, reward: null };
let state = EMPTY;
let started = false;
const subs = new Set<() => void>();
const set = (x: Partial<State>) => { state = { ...state, ...x }; subs.forEach((f) => f()); };

async function load() {
  try {
    if (!(await api.meta()).features?.includes("arcade")) return;
    set({ on: true });
    set({ progress: await api.progress() });
  } catch { setTimeout(() => void load(), 5000); } // the free server may still be waking up
}
function start() {
  started = true;
  window.addEventListener("reward", (e) => {
    const reward = (e as CustomEvent<Paid>).detail;
    set({ on: true, reward, progress: reward.progress });
    if (reward.level_up) cue("levelup");
  });
  window.addEventListener("snapshot", (e) => set({ progress: (e as CustomEvent<Progress>).detail }));
  window.addEventListener("look", (e) => {
    if (state.progress) set({ progress: { ...state.progress, avatar: (e as CustomEvent<Progress["avatar"]>).detail } });
  });
  window.addEventListener("gifts", () => void load()); // a level may wait unclaimed after a match
  window.addEventListener("account", () => void load());
  void load();
}
const subscribe = (f: () => void) => {
  if (!started) start();
  subs.add(f);
  return () => void subs.delete(f);
};
export const useArcade = () => useSyncExternalStore(subscribe, () => state, () => EMPTY);
