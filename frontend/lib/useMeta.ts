"use client";
import { useEffect, useState } from "react";
import { api, type Meta } from "./api";

const RETRY_MS = 5000;
let cached: Promise<Meta> | null = null;
/** Retries until the API answers: the free server sleeps and can take a minute to wake. */
const load = (pause = 1000): Promise<Meta> =>
  api.meta().catch(() => new Promise<void>((ok) => setTimeout(ok, pause)).then(() => load(Math.min(pause * 2, RETRY_MS))));
/** Meta is fetched once per page load and shared; null until the API answers. */
export function useMeta(): Meta | null {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => {
    cached ??= load();
    void cached.then(setMeta);
  }, []);
  return meta;
}
