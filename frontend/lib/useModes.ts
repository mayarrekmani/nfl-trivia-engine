"use client";
import { modes } from "./copy";
import { useMeta } from "./useMeta";

/** The modes the API has switched on. The first three are always on. */
export function useModes() {
  const on = useMeta()?.features ?? [];
  return modes.filter((m) => !("feature" in m) || on.includes(m.feature));
}
