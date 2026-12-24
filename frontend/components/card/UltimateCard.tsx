"use client";
import { useEffect, useRef, useState } from "react";
import type { UCard } from "@/lib/api";

// Rarity is shown by shape (pips), a written label and its own finish, never by colour alone.
const RARITIES = ["Common", "Uncommon", "Rare", "Elite", "Iconic"];
const FOIL = new Set(["Elite", "Iconic"]);
const FIVE = [["str", "STR", "Strength"], ["spd", "SPD", "Speed"], ["skl", "SKL", "Skill"], ["def", "DEF", "Defense"], ["clt", "CLT", "Clutch"]] as const;

/** Our own drawing: a helmeted player from the chest up, in the team's colours. */
function Silhouette() {
  return (
    <svg className="ucard-art" viewBox="0 0 100 110" aria-hidden="true">
      <path className="pads" d="M4 110c0-22 8-34 24-38l10-4h24l10 4c16 4 24 16 24 38z" />
      <path className="trim" d="M13 110c0-14 3-24 10-31l8-2c-6 9-8 20-8 33zm74 0c0-14-3-24-10-31l-8-2c6 9 8 20 8 33zM38 68l12 14 12-14h-6l-6 7-6-7z" />
      <path className="helmet" d="M22 42C22 21 35 8 52 8c18 0 29 13 29 31v5l-14 2-3 14c-3 6-9 9-15 9-16 0-27-12-27-27z" />
      <path className="trim" d="M47 8.5c10 3 17 14 18 30h-6C58 23 52 12 43 9z" />
      <path className="mask" d="M81 44 56 47l-2 9 25-1m-25 1 3 10 16-3M68 46l1 17" />
      <circle className="mask" cx="45" cy="45" r="5" />
    </svg>
  );
}

function Face({ c }: { c: UCard }) {
  const pips = RARITIES.indexOf(c.rarity) + 1;
  const url = c.photo?.url ?? c.headshot;
  const [broken, setBroken] = useState<string | null>(null); // a dead image link falls back to the drawing
  const line = (c.season_line.length ? c.season_line : c.career_line).slice(0, 4);
  return (
    <div className="ucard-front">
      <div className="ucard-photo">
        {url && broken !== url
          // eslint-disable-next-line @next/next/no-img-element
          ? <img src={url} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(url)} />
          : <Silhouette />}
      </div>
      <p className="ucard-rating"><span>{c.rating}</span><abbr title={c.position}>{c.position}</abbr></p>
      <p className="ucard-series">{c.series}{c.season_year ? ` ${c.season_year}` : ""}</p>
      <div className="ucard-banner">
        <h2 className={c.display_name.length > 16 ? "long" : undefined}>{c.display_name}</h2>
        <p className="ucard-team">{c.team_name ?? c.team ?? "NFL"}</p>
        <p className="ucard-rarity"><span aria-hidden="true">{"◆".repeat(pips)}{"◇".repeat(5 - pips)}</span> {c.rarity}</p>
      </div>
      <dl className="ucard-stats">{c.stats
        ? FIVE.map(([k, short, long]) => <div key={k}><dt><abbr title={long}>{short}</abbr></dt><dd>{c.stats![k]}</dd></div>)
        : line.map((s) => <div key={s.label}><dt>{s.label}</dt><dd>{s.value.toLocaleString()}</dd></div>)}</dl>
    </div>
  );
}

function Back({ c, used }: { c: UCard; used?: number }) {
  return (
    <div className="ucard-back">
      <h2>{c.display_name}</h2>
      <ul className="ucard-attrs">{(c.stats ? FIVE.map(([k, , long]) => ({ label: long, value: c.stats![k] })) : c.attributes).map((a) => (
        <li key={a.label}><span>{a.label}</span> <b>{a.value}</b><i aria-hidden="true" style={{ "--v": `${a.value}%` } as React.CSSProperties} /></li>
      ))}</ul>
      {c.season_line.length > 0 && <p><b>{c.season_year}:</b> {c.season_line.map((s) => `${s.label} ${s.value.toLocaleString()}`).join(", ")}</p>}
      <p>{c.history}</p>
      {c.career_line.length > 0 && <p><b>Career:</b> {c.career_line.map((s) => `${s.label} ${s.value.toLocaleString()}`).join(", ")}</p>}
      <div className="ucard-table" role="region" aria-label={`${c.display_name} seasons`} tabIndex={0}>
        <table>
          <thead><tr><th scope="col">Year</th>{c.columns.map((k) => <th key={k.key} scope="col" className="n">{k.label}</th>)}</tr></thead>
          <tbody>{c.table.map((r) => <tr key={String(r.season)}><th scope="row">{r.season}</th>{c.columns.map((k) => <td key={k.key} className="n">{Number(r[k.key] ?? 0).toLocaleString()}</td>)}</tr>)}</tbody>
        </table>
      </div>
      <p className="ucard-credit">{c.formula}, from {c.rating_source} data. {c.photo
        ? <>Photo: {c.photo.author}, <a href={c.photo.page_url} target="_blank" rel="noreferrer">{c.photo.license}</a>.</>
        : c.headshot
          ? <>Headshot: {new URL(c.headshot).hostname}, linked from nflverse data.</>
          : "No photo: original drawing."}</p>
      {used != null && <p>Used {used} {used === 1 ? "time" : "times"} for a card bonus.</p>}
    </div>
  );
}

/** One collectible card. Click, tap, Enter or F turns it over; reduced motion cross-fades instead. */
export default function UltimateCard({ card: c, used }: { card: UCard; used?: number }) {
  const [flipped, setFlipped] = useState(false);
  const el = useRef<HTMLDivElement>(null);
  const foil = FOIL.has(c.rarity);
  const glint = (x: number, y: number) => {
    el.current?.style.setProperty("--mx", `${x}%`);
    el.current?.style.setProperty("--my", `${y}%`);
  };
  const move = (e: React.PointerEvent) => {
    const r = e.currentTarget.getBoundingClientRect();
    glint(((e.clientX - r.left) / r.width) * 100, ((e.clientY - r.top) / r.height) * 100);
  };
  // Foil also follows the device's tilt. shortcut: iOS only reports tilt after a permission
  // prompt, which we do not show; add DeviceOrientationEvent.requestPermission if players ask.
  useEffect(() => {
    if (!foil) return;
    const tilt = (e: DeviceOrientationEvent) => {
      if (e.gamma == null || e.beta == null) return;
      const clamp = (v: number) => Math.max(0, Math.min(100, v));
      glint(clamp(50 + e.gamma * 1.6), clamp(50 + (e.beta - 45) * 1.6));
    };
    window.addEventListener("deviceorientation", tilt);
    return () => window.removeEventListener("deviceorientation", tilt);
  }, [foil]);
  return (
    <div
      ref={el}
      className={`ucard ${flipped ? "flipped" : ""} ${foil ? "foil" : ""} r-${c.rarity.toLowerCase()}`}
      style={{ "--team": c.team_color ?? "#334155", "--team2": c.team_color2 ?? "#94A3B8" } as React.CSSProperties}
      onPointerMove={move}
    >
      <button
        type="button"
        className="ucard-flip"
        aria-pressed={flipped}
        aria-label={`Flip ${c.display_name}, ${c.rarity} ${c.series} card, rated ${c.rating}. ${flipped ? "Show front" : "Show back"} (F)`}
        onClick={() => setFlipped(!flipped)}
        onKeyDown={(e) => { if (e.key === "f" || e.key === "F") setFlipped(!flipped); }}
      ><span aria-hidden="true">Flip</span></button>
      <div className="ucard-side front" aria-hidden={flipped}><Face c={c} /></div>
      <div className="ucard-side back" aria-hidden={!flipped} inert={!flipped}><Back c={c} used={used} /></div>
    </div>
  );
}
