"use client";
import { useEffect, useRef, useState } from "react";
import { api, type Level } from "./api";

/** A difficulty select's value: starts at `fallback`, becomes the player's remembered level once known, unless they already chose. */
export function useLevel<T extends string = Level>(fallback: T, keep = false): [T, (d: T) => void] {
  const [v, setV] = useState<T>(fallback);
  const touched = useRef(false);
  useEffect(() => { void api.level().then((d) => { if (d && !keep && !touched.current) setV(d as T); }); }, [keep]);
  return [v, (d) => { touched.current = true; setV(d); }];
}
