import { useRef, useState } from "react";
import { ApiError } from "./api";

/** One request at a time, its error, and the same request again for the error's "Try again" (R927). */
export function useAct() {
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const working = useRef(false);
  const last = useRef<(() => Promise<void>) | null>(null);
  // `again` replaces `fn` on retry, for a request that must not be sent twice: read the state back instead
  const act = async (fn: () => Promise<void>, again = fn) => {
    if (working.current) return; // a double click sends once
    working.current = true; last.current = again; setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry.")); }
    finally { working.current = false; setBusy(false); }
  };
  const retry = () => { if (last.current) void act(last.current); };
  return { act, retry, error, busy };
}
