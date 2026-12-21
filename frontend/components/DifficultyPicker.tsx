"use client";
import { api, type Level } from "@/lib/api";
import { useLevel } from "@/lib/useLevel";
import { useMeta } from "@/lib/useMeta";

const LEVELS: Level[] = ["easy", "medium", "hard"];

/** Your level for every mode; saved on the server when you pick it. Hidden while the feature is off. */
export default function DifficultyPicker() {
  const [level, setLevel] = useLevel<Level>("easy");
  const on = useMeta()?.features?.includes("difficulty");
  if (!on) return null;
  const pick = (d: Level) => { setLevel(d); api.setDifficulty(d).catch(() => {}); };
  return (
    <fieldset className="difficulty">
      <legend>Your difficulty</legend>
      <div className="radios">
        {LEVELS.map((d) => <label key={d}><input type="radio" name="level" checked={level === d} onChange={() => pick(d)} />{d[0].toUpperCase() + d.slice(1)}</label>)}
      </div>
    </fieldset>
  );
}
