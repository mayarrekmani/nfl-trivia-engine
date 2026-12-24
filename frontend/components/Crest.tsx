import type { GridLabel } from "@/lib/api";

const SHORT: Record<string, string> = {
  Alabama: "ALA", "Ohio State": "OSU", LSU: "LSU", Georgia: "UGA", Florida: "UF", Michigan: "MICH",
  Miami: "MIA", USC: "USC", "Notre Dame": "ND", Texas: "TEX", Oklahoma: "OU", "Penn State": "PSU",
};

/** Our own drawing, never a real logo: a shield in the two colours with initials. Hover or focus says it in words. */
export default function Crest({ label }: { label: GridLabel }) {
  const value = label.value ?? label.label; // the web can deploy before the API
  const short = label.kind === "college" ? (SHORT[value] ?? value.slice(0, 3).toUpperCase()) : value.slice(0, 4);
  return (
    <span className="crest" tabIndex={0} role="img" aria-label={label.label}>
      <svg viewBox="0 0 64 72" aria-hidden="true">
        <path d="M4 6 32 1l28 5v32c0 17-12 27-28 33C16 65 4 55 4 38z" style={{ fill: label.color ?? "#334155", stroke: label.color2 ?? "#94A3B8" }} strokeWidth="5" />
        <path d="M8 50h48" style={{ stroke: label.color2 ?? "#94A3B8" }} strokeWidth="3" />
        <text x="32" y="38" className={short.length > 3 ? "long" : undefined}>{short}</text>
      </svg>
      <span className="tip" aria-hidden="true">{label.label}</span>
    </span>
  );
}
