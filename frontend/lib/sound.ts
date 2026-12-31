/** Short synthesized effects (Web Audio, no files) and phone vibration. Muted choice is remembered. */
export type Cue = "correct" | "wrong" | "streak" | "tick" | "reveal" | "end" | "levelup" | "warning" | "surprise" | "buy" | "charge" | "burst" | "heart" | "fanfare";

const KEY = "nfl-trivia-muted";
export const isMuted = () => { try { return localStorage.getItem(KEY) === "1"; } catch { return false; } };
export const setMuted = (m: boolean) => { try { localStorage.setItem(KEY, m ? "1" : "0"); } catch { /* not remembered */ } };
const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// [frequency in Hz, start in seconds, length in seconds]
const NOTES: Record<Cue, [number, number, number][]> = {
  correct: [[660, 0, 0.09], [990, 0.09, 0.14]],
  streak: [[660, 0, 0.08], [880, 0.08, 0.08], [1320, 0.16, 0.18]],
  wrong: [[196, 0, 0.12], [147, 0.12, 0.2]],
  tick: [[1500, 0, 0.015]],
  reveal: [[392, 0, 0.1], [523, 0.1, 0.18]],
  end: [[523, 0, 0.1], [392, 0.1, 0.1], [262, 0.2, 0.22]],
  levelup: [[523, 0, 0.09], [659, 0.09, 0.09], [784, 0.18, 0.09], [1047, 0.27, 0.3]],
  warning: [[880, 0, 0.08], [880, 0.16, 0.08]],
  buy: [[988, 0, 0.06], [1319, 0.06, 0.18]],
  charge: [[131, 0, 0.3], [165, 0.3, 0.3], [208, 0.6, 0.3], [262, 0.9, 0.3], [330, 1.2, 0.25], [415, 1.45, 0.3]],
  burst: [[1047, 0, 0.05], [1568, 0.04, 0.08], [2093, 0.1, 0.35]],
  heart: [[150, 0, 0.09], [120, 0.14, 0.12]],
  // a short brass call for a full Roll Call list
  fanfare: [[523, 0, 0.12], [523, 0.13, 0.09], [523, 0.23, 0.09], [659, 0.33, 0.26], [523, 0.62, 0.1], [784, 0.74, 0.6]],
  surprise: [[784, 0, 0.07], [1175, 0.07, 0.07], [784, 0.14, 0.07], [1175, 0.21, 0.14]],
};
const BUZZ: Partial<Record<Cue, number | number[]>> = { correct: 30, streak: [30, 40, 30], wrong: [60, 40, 60], reveal: 20, levelup: [40, 40, 80], buy: 20, charge: [20, 250, 30, 200, 45, 150, 60, 100, 80], burst: 120 };
const HAPTICS = "nfl-trivia-haptics-off";
/** Until the vibrate switch is used (it only exists with the arcade on), muting also stops vibration. */
export const hapticsOff = () => { try { const v = localStorage.getItem(HAPTICS); return v === null ? isMuted() : v === "1"; } catch { return false; } };
export const setHapticsOff = (off: boolean) => { try { localStorage.setItem(HAPTICS, off ? "1" : "0"); } catch { /* not remembered */ } };

let ctx: AudioContext | null = null;

// iOS only starts audio from inside a tap or a key press, and most cues follow a server reply.
function unlock(): void {
  if (isMuted()) return;
  try {
    ctx ??= new AudioContext();
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
  } catch { /* no audio on this device */ }
}
if (typeof window !== "undefined") for (const e of ["pointerup", "keydown"]) window.addEventListener(e, unlock, true);

export function cue(name: Cue, quiet = false): void {
  if (typeof window === "undefined") return;
  if (!quiet) window.dispatchEvent(new CustomEvent("cue", { detail: name })); // banners, with or without sound
  if (!hapticsOff() && !calm() && BUZZ[name]) navigator.vibrate?.(BUZZ[name]);
  if (isMuted() || (name === "tick" && calm())) return; // ticks belong to the spin, which is skipped
  try {
    ctx ??= new AudioContext();
    if (ctx.state === "suspended") ctx.resume().catch(() => {}); // Firefox rejects if the page leaves first
    for (const [freq, at, len] of NOTES[name]) {
      const osc = ctx.createOscillator(), gain = ctx.createGain(), t = ctx.currentTime + at;
      osc.type = name === "wrong" || name === "fanfare" ? "sawtooth" : name === "heart" ? "sine" : "triangle";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(name === "tick" ? 0.03 : name === "heart" ? 0.16 : name === "fanfare" ? 0.05 : 0.08, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + len);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + len);
    }
  } catch { /* no audio on this device: the game is fine without it */ }
}

/** Cuts off what is still playing or buzzing, for a Skip. */
export function hush(): void {
  ctx?.close().catch(() => {});
  ctx = null;
  navigator.vibrate?.(0);
}
