"use client";
import { useEffect, useState } from "react";
import { api, type Meta } from "./api";

let cached: Promise<Meta> | null = null;
/** Meta is fetched once per page load and shared; null while loading or when the API is down. */
export function useMeta(): Meta | null {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => {
    cached ??= api.meta();
    cached.then(setMeta, () => { cached = null; });
  }, []);
  return meta;
}
