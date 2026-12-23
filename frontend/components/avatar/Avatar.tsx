/** The mascot, drawn in layers from the part numbers the server stored. Original art, no logos. */
export type Look = Partial<Record<"shape" | "helmet" | "mask" | "jersey" | "eyeblack" | "accessory", number>> & {
  number?: number | string; nickname?: string; team?: string; team_name?: string; team_color?: string;
};

export const COLORS = ["#C8102E", "#1D4ED8", "#15803D", "#FFC21A", "#6D28D9", "#EA580C", "#0F766E", "#111827", "#E5E7EB", "#DB2777"];
export const NAMES: Record<string, string[]> = {
  shape: ["Classic", "Retro", "Aero"],
  helmet: ["Red", "Blue", "Green", "Gold", "Purple", "Orange", "Teal", "Black", "Silver", "Pink"],
  mask: ["Two bar", "Three bar", "Cage", "Single bar"],
  jersey: ["Red", "Blue", "Green", "Gold", "Purple", "Orange", "Teal", "Black", "Silver", "Pink"],
  eyeblack: ["None", "Bars", "Stripes", "Arrows"],
  accessory: ["None", "Visor", "Headband", "Towel", "Star", "Mustache", "Headset", "Crown", "Champion trophy"],
};

const SHELLS = [
  "M18 52C18 26 32 12 52 12s32 15 32 36v8H70V42H38v22H24c-4-3-6-7-6-12z",
  "M20 56C20 24 34 14 51 14s31 12 31 34v10H70V42H38v24H28c-5-2-8-5-8-10z",
  "M14 56C16 26 34 10 56 12c18 2 30 18 30 38l-4 8H70V42H38v20l-14 2-10-8z",
];
const MASKS = ["M38 62h36M40 70h30M74 44v26", "M38 58h38M38 65h36M40 72h30M76 44v28", "M38 60h38M40 72h32M52 58v14M64 58v14M76 44v28", "M38 66h36M74 44v22"];
const EYEBLACK = ["", "M42 56h9M61 56h9", "M42 55h9M42 58h9M61 55h9M61 58h9", "M42 55l9 3-9 1zM70 55l-9 3 9 1z"];

export default function Avatar({ look, size = 96, label }: { look?: Look | null; size?: number; label?: string }) {
  const at = (k: "shape" | "helmet" | "mask" | "jersey" | "eyeblack" | "accessory") => look?.[k] ?? 0;
  const helmet = COLORS[at("helmet")], extra = at("accessory");
  // jersey -1: the favorite team's color, red without one
  const jersey = COLORS[look?.jersey ?? -1] ?? (look?.team_color || COLORS[0]);
  const ink = { fill: "#fff", stroke: "#111827", strokeWidth: 3, paintOrder: "stroke" };
  return (
    <svg className="avatar" viewBox="0 0 100 100" width={size} height={size} role={label ? "img" : undefined} aria-label={label} aria-hidden={label ? undefined : true}>
      <path d="M12 100c2-16 12-22 24-23l14 6 14-6c12 1 22 7 24 23z" fill={jersey} stroke="#111827" strokeWidth="2" />
      <text x="50" y="98" textAnchor="middle" fontSize="15" fontWeight="800" {...ink}>{look?.number ?? 0}</text>
      {look?.team && <text x="28" y="94" textAnchor="middle" fontSize="9" fontWeight="800" {...ink}>{look.team}</text>}
      <ellipse cx="54" cy="57" rx="22" ry="23" fill="#B5763F" />
      <circle cx="47" cy="50" r="3" fill="#111827" /><circle cx="65" cy="50" r="3" fill="#111827" />
      <path d="M50 68q6 4 12 0" fill="none" stroke="#111827" strokeWidth="2" strokeLinecap="round" />
      <path d={EYEBLACK[at("eyeblack")]} stroke="#111827" strokeWidth={at("eyeblack") === 3 ? 1 : 2} fill="#111827" />
      {extra === 5 && <path d="M46 63q10-6 20 0q-10 6-20 0z" fill="#111827" />}
      <path d={SHELLS[at("shape")]} fill={helmet} stroke="#111827" strokeWidth="2" />
      <circle cx="31" cy="50" r="5" fill="#111827" opacity=".35" />
      {extra === 1 && <path d="M38 42h36l-2 12H42z" fill="#7DB2FF" opacity=".55" />}
      {extra === 2 && <path d="M38 42h38v5H38z" fill="#F2F4EF" stroke="#111827" />}
      {extra === 3 && <path d="M70 80h12l2 20H72z" fill="#F2F4EF" stroke="#111827" />}
      {extra === 4 && <path d="M42 20l3 6 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1z" fill="#FFF7D6" stroke="#111827" />}
      {extra === 6 && <path d="M28 42q-6 4-4 14l22 14" fill="none" stroke="#F2F4EF" strokeWidth="4" strokeLinecap="round" />}
      {extra === 7 && <path d="M36 14l2-13 9 8 6-9 6 9 9-8 1 13z" fill="#FFC21A" stroke="#111827" />}
      {extra === 8 && <path d="M74 74h20v6c0 8-4 12-8 13v4h6v4H76v-4h6v-4c-4-1-8-5-8-13zM74 76h-5c0 6 3 9 7 9M94 76h5c0 6-3 9-7 9" fill="#FFC21A" stroke="#111827" strokeWidth="1.5" />}
      <path d={MASKS[at("mask")]} fill="none" stroke="#9CA3AF" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}
