/** Short synthesized effects (Web Audio, no files) and phone vibration. Muted choice is remembered. */
export type Cue = "correct" | "wrong" | "streak" | "tick" | "reveal" | "end";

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
};
const BUZZ: Partial<Record<Cue, number | number[]>> = { correct: 30, streak: [30, 40, 30], wrong: [60, 40, 60], reveal: 20 };

let ctx: AudioContext | null = null;

export function cue(name: Cue): void {
  if (typeof window === "undefined" || isMuted()) return;
  if (!calm() && BUZZ[name]) navigator.vibrate?.(BUZZ[name]);
  if (name === "tick" && calm()) return; // ticks belong to the spin, which is skipped
  try {
    ctx ??= new AudioContext();
    if (ctx.state === "suspended") void ctx.resume();
    for (const [freq, at, len] of NOTES[name]) {
      const osc = ctx.createOscillator(), gain = ctx.createGain(), t = ctx.currentTime + at;
      osc.type = name === "wrong" ? "sawtooth" : "triangle";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(name === "tick" ? 0.03 : 0.08, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + len);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + len);
    }
  } catch { /* no audio on this device: the game is fine without it */ }
}
