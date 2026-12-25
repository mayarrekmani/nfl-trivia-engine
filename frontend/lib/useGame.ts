"use client";
import { LEVEL_EVENT } from "@/lib/useLevel";
import { useCallback, useEffect, useRef, useState } from "react";
import { cue } from "./sound";
import { api, ApiError, type Challenge, type GenerateBody, type Keep, type Mode, type Reveal, type Settings, type Stats, type ValidateResponse } from "./api";

export interface Try { label: string; resp: ValidateResponse }
export type Phase = "idle" | "loading" | "playing" | "ended";
const key = (mode: Mode) => `nfl-trivia-session-${mode}`;
export const storedSessionId = (mode: Mode) => (typeof window === "undefined" ? null : sessionStorage.getItem(key(mode)));

/** One game round at a time for one mode. Stale responses (older than the latest action) are dropped. */
export function useGame(mode: Mode) {
  const [phase, setPhase] = useState<Phase>("idle");
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [tries, setTries] = useState<Try[]>([]);
  const [last, setLast] = useState<ValidateResponse | null>(null);
  const [reveal, setReveal] = useState<Reveal | null>(null);
  const [offsetMs, setOffsetMs] = useState(0);
  const [expired, setExpired] = useState(false);
  const [base, setBase] = useState(0); // correct answers before this round, to count this round's
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const token = useRef(0);
  const sid = useRef<string | null>(null);
  const retryFn = useRef<(() => Promise<ApiError | null>) | null>(null);
  const challengeRef = useRef<Challenge | null>(null);
  const phaseRef = useRef<Phase>("idle");
  const statsRef = useRef<Stats | null>(null);
  const lastOver = useRef<Partial<Settings>>({}); // the setup the player chose; /game/next would ignore it
  const prevPhase = useRef<Phase>("idle");
  const ahead = useRef<Promise<unknown>>(Promise.resolve()); // the next round being prepared

  const go = (p: Phase) => { phaseRef.current = p; setPhase(p); };
  const putStats = (x: Stats) => { statsRef.current = x; setStats(x); };
  /** Totals are a nicety: a failed fetch must never fail the action around it. */
  const refreshStats = async (id: string, live: () => boolean, over?: Partial<Settings>) => {
    try { const s = await api.session(id); if (live()) { putStats(s.stats); setSettings({ ...s.settings, ...(over ?? lastOver.current) }); } } catch { /* keep the old totals */ }
  };

  // Runs an API action; only the newest action may touch state.
  const run = useCallback(async (fn: (live: () => boolean) => Promise<void>): Promise<ApiError | null> => {
    const mine = ++token.current;
    const live = () => mine === token.current;
    const attempt = async (): Promise<ApiError | null> => {
      setBusy(true); setError(null);
      try { await fn(live); return null; } catch (e) {
        const err = e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry.");
        if (live()) setError(err);
        return err;
      } finally { if (live()) setBusy(false); }
    };
    retryFn.current = attempt;
    return attempt();
  }, []);

  const accept = (c: Challenge) => {
    if (c.surprise) cue("surprise");
    sid.current = c.session_id;
    sessionStorage.setItem(key(mode), c.session_id);
    challengeRef.current = c;
    setBase(statsRef.current?.correct ?? 0);
    setChallenge(c); setExpired(false); setTries([]); setLast(null); setReveal(null);
    setOffsetMs(Date.parse(c.server_now) - Date.now());
    go("playing");
  };

  // Resume the stored session's totals after a reload; the open round itself is not restorable, so play restarts cleanly.
  useEffect(() => {
    const id = storedSessionId(mode);
    if (!id) return;
    const mine = token.current;
    api.session(id).then(
      (s) => { if (mine === token.current) { sid.current = id; putStats(s.stats); setSettings(s.settings); } },
      (e) => { if (e instanceof ApiError && e.status === 404) sessionStorage.removeItem(key(mode)); },
    );
  }, [mode]);

  const picked = useRef<Settings["difficulty"] | null>(null);
  useEffect(() => {
    const hear = (e: Event) => { picked.current = (e as CustomEvent<Settings["difficulty"]>).detail; };
    window.addEventListener(LEVEL_EVENT, hear);
    return () => window.removeEventListener(LEVEL_EVENT, hear);
  }, []);

  const request = (id: string | null, over: Partial<Settings>, keep?: Keep, avoid?: Keep): GenerateBody =>
    ({ ...over, mode, ...(id ? { session_id: id } : {}), ...(keep ? { keep } : {}), ...(avoid ? { avoid } : {}) });
  const chosenOver = (over: Partial<Settings>) => (picked.current ? { ...over, difficulty: picked.current } : over);

  // While the result is read, the server prepares the next round (R620). It sends nothing, so failing costs nothing.
  useEffect(() => {
    if (reveal && sid.current) ahead.current = api.generate({ ...request(sid.current, chosenOver(lastOver.current)), ahead: true }).catch(() => {});
  }, [reveal]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Resolves to the error, or null on success. Only shows "loading" from idle, so a failed reroll leaves the open round playable. */
  const generate = useCallback((over: Partial<Settings> = {}, keep?: Keep, avoid?: Keep) => run(async (live) => {
    const fromIdle = phaseRef.current === "idle";
    if (fromIdle) go("loading");
    over = chosenOver(over);
    if (Object.keys(over).length) lastOver.current = over;
    const body = (id: string | null) => request(id, over, keep, avoid);
    await ahead.current;
    let c: Challenge;
    try { c = await api.generate(body(sid.current)); } catch (e) {
      if (!(e instanceof ApiError && e.status === 404 && sid.current)) { if (fromIdle && live()) go("idle"); throw e; }
      c = await api.generate(body(null)); // stored session is gone
    }
    if (!live()) return;
    accept(c);
    void refreshStats(c.session_id, live); // not awaited: a slow score must not block the first answer
  }), [mode, run]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Next round with the setup the player chose. If it fails, go back to setup so it can be changed. */
  const next = useCallback(async () => {
    const err = await generate(lastOver.current);
    if (err && phaseRef.current === "ended") { challengeRef.current = null; setChallenge(null); go("idle"); }
    return err;
  }, [generate]);

  const finish = (r: Reveal) => { setReveal(r); go("ended"); };

  const submit = useCallback((a: { answer?: string; player_id?: string; label: string }) => {
    const c = challengeRef.current;
    if (!c || phaseRef.current !== "playing") return Promise.resolve();
    return run(async (live) => {
      let resp: ValidateResponse;
      try { resp = await api.validate(c.challenge_id, a.player_id ? { player_id: a.player_id } : { answer: a.answer }); } catch (e) {
        // 409: the server already ended the round (an earlier answer got through); show its reveal instead of failing forever
        if (e instanceof ApiError && e.status === 409) { await doReveal(c, live); return; }
        throw e;
      }
      if (!live()) return;
      setLast(resp); putStats(resp.stats); if (resp.result === "expired") setExpired(true);
      const label = resp.player?.name ?? a.label;
      // repeating a wrong answer costs nothing (D27), so it is listed once
      setTries((t) => (t.some((x) => x.label === label && x.resp.result === resp.result) ? t : [{ label, resp }, ...t]));
      setChallenge((x) => (x ? { ...x, attempts_left: resp.attempts_left } : x));
      if (resp.round_over && resp.reveal) finish(resp.reveal);
      else if (resp.round_over) await doReveal(c, live);
    });
  }, [run]); // eslint-disable-line react-hooks/exhaustive-deps

  async function doReveal(c: Challenge, live: () => boolean) {
    go("ended");
    const r = await api.reveal(c.challenge_id);
    if (live()) setReveal(r);
    await refreshStats(c.session_id, live);
  }

  /** Give up, or time ran out: the server ends the round and returns the reveal. */
  const giveUp = useCallback(() => {
    const c = challengeRef.current;
    if (!c || phaseRef.current === "idle" || phaseRef.current === "loading") return Promise.resolve();
    return run((live) => doReveal(c, live));
  }, [run]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Timer ran out: remember it for the summary, then let the server end the round. */
  const expire = useCallback(() => { setExpired(true); return giveUp(); }, [giveUp]);

  // Keyboard users keep their place: focus the answer box (or the prompt) when a round starts, and the heading after Play again.
  const id = challenge?.challenge_id;
  useEffect(() => {
    if (!id || document.activeElement !== document.body) return;
    const el = document.querySelector<HTMLElement>(".combo input") ?? document.getElementById("challenge-prompt");
    el?.setAttribute("tabindex", el.tagName === "INPUT" ? (el.getAttribute("tabindex") ?? "0") : "-1");
    el?.focus({ preventScroll: true }); // the card, photo or reels above stay in view
  }, [id]);
  useEffect(() => {
    if (phase === "idle" && prevPhase.current === "ended") { const h = document.querySelector<HTMLElement>("h1"); h?.setAttribute("tabindex", "-1"); h?.focus(); }
    prevPhase.current = phase;
  }, [phase]);

  // PLAY RANDOM on the home page arrives with ?play=1: start at once, easy for a new player
  useEffect(() => {
    const level = new URLSearchParams(window.location.search).get("play");
    if (!level) return;
    window.history.replaceState(null, "", window.location.pathname);
    void api.level().then((d) => generate({ difficulty: d ?? (level === "new" ? "easy" : "medium") }));
  }, [generate]);

  const reset = useCallback(() => { token.current++; setExpired(false); challengeRef.current = null; setChallenge(null); setTries([]); setLast(null); setReveal(null); setError(null); setBusy(false); go("idle"); }, []);
  const retry = useCallback(() => retryFn.current?.(), []);

  const named = reveal?.accepted ? reveal.accepted.length : Math.max(0, (stats?.correct ?? 0) - base); // from the server, not local tries
  const outcome = expired ? "timeout" as const : named > 0 ? "right" as const : last?.round_over ? "wrong" as const : "gaveup" as const;
  return { outcome, named, expired, expire, phase, challenge, stats, settings, tries, last, reveal, offsetMs, busy, error, generate, next, submit, giveUp, reset, retry };
}
