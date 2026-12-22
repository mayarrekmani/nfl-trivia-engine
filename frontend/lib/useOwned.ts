"use client";
import { useEffect, useState } from "react";
import { api } from "./api";
import { useMeta } from "./useMeta";

let cache: Promise<Set<string>> | null = null;
/** Call after a pack is opened, so the badges catch up. */
export const forgetOwned = () => { cache = null; };
const NONE = new Set<string>();

/** Players the person holds a card of, fetched once there are suggestions to mark. */
export function useOwned(wanted: boolean): Set<string> {
  const on = !!useMeta()?.features?.includes("ultimate");
  const [owned, setOwned] = useState(NONE);
  useEffect(() => {
    if (!on || !wanted) return;
    cache ??= api.owned().then((ids) => new Set(ids), () => { cache = null; return NONE; });
    void cache.then(setOwned);
  }, [on, wanted]);
  return owned;
}
