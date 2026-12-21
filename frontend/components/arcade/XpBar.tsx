import type { Progress } from "@/lib/api";

export default function XpBar({ p }: { p: Progress }) {
  const max = p.level_need || 1, now = p.level_need ? p.level_xp : 1;
  return (
    <span className="xp" role="progressbar" aria-label="XP to the next level" aria-valuemin={0} aria-valuemax={max} aria-valuenow={now}>
      <span style={{ width: `${(now / max) * 100}%` }} />
    </span>
  );
}
