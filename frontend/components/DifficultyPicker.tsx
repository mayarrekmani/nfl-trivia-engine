"use client";
import type { Level } from "@/lib/api";
import { useLevel } from "@/lib/useLevel";
import { useMeta } from "@/lib/useMeta";

const LEVELS: Level[] = ["easy", "medium", "hard"];

/** What a level means, shown before a round starts (R921). */
export const LEVEL_HINT: Record<string, string> = {
  easy: "Well-known players, with four choices where the mode offers them.",
  medium: "Well-known and solid players.",
  hard: "Any player, including little-known ones.",
  expert: "Any player, with the biggest score multiplier.",
  random: "A level is picked for you each round.",
};

/** Your level for every mode; saved on the server when you pick it. Hidden while the feature is off. */
export default function DifficultyPicker() {
  const [level, setLevel] = useLevel<Level>("easy");
  const on = useMeta()?.features?.includes("difficulty");
  if (!on) return null;
  return (
    <fieldset className="difficulty">
      <legend>Your difficulty</legend>
      <div className="radios">
        {LEVELS.map((d) => <label key={d}><input type="radio" name="level" checked={level === d} onChange={() => setLevel(d)} />{d[0].toUpperCase() + d.slice(1)}</label>)}
      </div>
      <p className="small">{LEVEL_HINT[level]}</p>
    </fieldset>
  );
}
