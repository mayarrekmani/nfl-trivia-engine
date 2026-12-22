"use client";
import { useRef, useState } from "react";
import type { UCard } from "@/lib/api";

// Rarity is shown by shape (pips), a written label and a foil on the top two, never by colour alone.
const RARITIES = ["Common", "Uncommon", "Rare", "Elite", "Iconic"];
const FOIL = new Set(["Elite", "Iconic"]);

function Face({ c }: { c: UCard }) {
  const pips = RARITIES.indexOf(c.rarity) + 1;
  return (
    <div className="ucard-front">
      <div className="ucard-photo">
        {c.photo
          // eslint-disable-next-line @next/next/no-img-element
          ? <img src={c.photo.url} alt="" loading="lazy" referrerPolicy="no-referrer" />
          : c.headshot
            // eslint-disable-next-line @next/next/no-img-element
            ? <img src={c.headshot} alt="" loading="lazy" referrerPolicy="no-referrer" />
            : <svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="36" r="18" /><path d="M14 100c0-26 16-40 36-40s36 14 36 40z" /></svg>}
      </div>
      <p className="ucard-rating"><span>{c.rating}</span><abbr title={c.position}>{c.position}</abbr></p>
      <p className="ucard-series">{c.series}{c.season_year ? ` ${c.season_year}` : ""}</p>
      <div className="ucard-banner">
        <h2>{c.display_name}</h2>
        <p className="small">{c.team_name ?? c.team ?? "NFL"}</p>
        <p className="ucard-rarity"><span aria-hidden="true">{"◆".repeat(pips)}{"◇".repeat(5 - pips)}</span> {c.rarity}</p>
      </div>
      <ul className="ucard-stats small">{(c.season_line.length ? c.season_line : c.career_line).slice(0, 4).map((s) => <li key={s.label}>{s.label} {s.value.toLocaleString()}</li>)}</ul>
    </div>
  );
}

function Back({ c, used }: { c: UCard; used?: number }) {
  return (
    <div className="ucard-back">
      <h2>{c.display_name}</h2>
      <p className="small">{c.history}</p>
      <ul className="ucard-attrs small">{c.attributes.map((a) => <li key={a.label}>{a.label} <b>{a.value}</b></li>)}</ul>
      {c.career_line.length > 0 && <p className="small"><b>Career:</b> {c.career_line.map((s) => `${s.label} ${s.value.toLocaleString()}`).join(", ")}</p>}
      <div className="ucard-table" role="region" aria-label={`${c.display_name} seasons`} tabIndex={0}>
        <table>
          <thead><tr><th scope="col">Year</th>{c.columns.map((k) => <th key={k.key} scope="col" className="n">{k.label}</th>)}</tr></thead>
          <tbody>{c.table.map((r) => <tr key={String(r.season)}><th scope="row">{r.season}</th>{c.columns.map((k) => <td key={k.key} className="n">{Number(r[k.key] ?? 0).toLocaleString()}</td>)}</tr>)}</tbody>
        </table>
      </div>
      <p className="small">{c.formula}, from {c.rating_source} data. {c.photo
        ? <>Photo: {c.photo.author}, <a href={c.photo.page_url} target="_blank" rel="noreferrer">{c.photo.license}</a>.</>
        : "No free photo found."}</p>
      {used != null && <p className="small">Used {used} {used === 1 ? "time" : "times"} for a card bonus.</p>}
    </div>
  );
}

/** One collectible card. Click, tap, Enter or F turns it over; reduced motion cross-fades instead. */
export default function UltimateCard({ card: c, used }: { card: UCard; used?: number }) {
  const [flipped, setFlipped] = useState(false);
  const el = useRef<HTMLDivElement>(null);
  // Foil follows the pointer. shortcut: no device tilt, add it with the DeviceOrientation API if wanted.
  const move = (e: React.PointerEvent) => {
    const r = e.currentTarget.getBoundingClientRect();
    el.current?.style.setProperty("--mx", `${((e.clientX - r.left) / r.width) * 100}%`);
    el.current?.style.setProperty("--my", `${((e.clientY - r.top) / r.height) * 100}%`);
  };
  return (
    <div
      ref={el}
      className={`ucard ${flipped ? "flipped" : ""} ${FOIL.has(c.rarity) ? "foil" : ""} r-${c.rarity.toLowerCase()}`}
      style={{ "--team": c.team_color ?? "#334155", "--team2": c.team_color2 ?? "#94A3B8" } as React.CSSProperties}
      onPointerMove={move}
    >
      <button
        type="button"
        className="ucard-flip"
        aria-pressed={flipped}
        aria-label={`${c.display_name}, ${c.rarity} ${c.series} card, rated ${c.rating}. ${flipped ? "Show front" : "Show back"} (F)`}
        onClick={() => setFlipped(!flipped)}
        onKeyDown={(e) => { if (e.key === "f" || e.key === "F") setFlipped(!flipped); }}
      />
      <div className="ucard-side front" aria-hidden={flipped}><Face c={c} /></div>
      <div className="ucard-side back" aria-hidden={!flipped}><Back c={c} used={used} /></div>
    </div>
  );
}
