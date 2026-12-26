"use client";
import { useEffect, useRef, useState } from "react";
import { api, type Level } from "./api";

/** A difficulty select's value: starts at `fallback`, becomes the player's remembered level once known, unless they already chose. */
export const LEVEL_EVENT = "level";

/** `ready` is false until the remembered level is known: a round started before would use `fallback`. */
export function useLevel<T extends string = Level>(fallback: T, keep = false): [T, (d: T) => void, boolean] {
  const [v, setV] = useState<T>(fallback);
  const touched = useRef(false);
  const [ready, setReady] = useState(false);
  useEffect(() => { void api.level().then((d) => { if (d && !keep && !touched.current) setV(d as T); setReady(true); }); }, [keep]);
  useEffect(() => {
    const hear = (e: Event) => { touched.current = true; setV((e as CustomEvent<T>).detail); };
    window.addEventListener(LEVEL_EVENT, hear);
    return () => window.removeEventListener(LEVEL_EVENT, hear);
  }, []);
  // One setting: every selector on the page follows, and easy, medium and hard are remembered.
  return [v, (d) => {
    window.dispatchEvent(new CustomEvent(LEVEL_EVENT, { detail: d }));
    if (d === "easy" || d === "medium" || d === "hard") api.setDifficulty(d as Level).catch(() => {});
  }, ready];
}
