"use client";
import { useRef, useState } from "react";
import type { Career, PlayerDetails } from "@/lib/api";
import Icon from "./Icon";
import TableWrap from "./TableWrap";
import { useMeta } from "@/lib/useMeta";

const labels: [keyof Career, string][] = [
  ["games", "Games"], ["passing_yards", "Passing yards"], ["passing_tds", "Passing TDs"], ["passing_interceptions", "Interceptions thrown"],
  ["rushing_yards", "Rushing yards"], ["rushing_tds", "Rushing TDs"], ["receptions", "Receptions"], ["receiving_yards", "Receiving yards"],
  ["receiving_tds", "Receiving TDs"], ["def_sacks", "Sacks"], ["def_interceptions", "Interceptions"],
  ["def_tackles", "Tackles"], ["def_fumbles_forced", "Forced fumbles"],
];

function Headshot({ url, over }: { url: string | null; over?: boolean }) {
  const [failed, setFailed] = useState(false);
  const ref = useRef<HTMLImageElement>(null);
  // A load error can fire before hydration; ref callback catches an image that already failed.
  const setRef = (el: HTMLImageElement | null) => { ref.current = el; if (el && el.complete && el.naturalWidth === 0) setFailed(true); };
  return (
    <div className="headshot">
      {url && !failed ? (
        // Plain img on purpose: linked headshots are never proxied, stored or optimised.
        // eslint-disable-next-line @next/next/no-img-element
        <img ref={setRef} src={url} alt="Mystery player headshot" referrerPolicy="no-referrer" onError={() => setFailed(true)} />
      ) : (
        <div className="fallback" role="img" aria-label="Photo unavailable">
          <Icon name="user" />
          <span className="small">{over ? "Photo unavailable." : "Photo unavailable. You can still guess."}</span>
        </div>
      )}
    </div>
  );
}

/** Headshot with attempts pips; pass attemptsLeft only while the round is open. */
export default function PlayerCard({ headshotUrl, attemptsLeft, over }: { headshotUrl: string | null; attemptsLeft?: number | null; over?: boolean }) {
  return (
    <div className="stack" style={{ gap: 12 }}>
      {/* key resets the failed state for each new headshot */}
      <Headshot key={headshotUrl ?? "none"} url={headshotUrl} over={over} />
      {attemptsLeft != null && (
        <div className="row">
          <span className="pips" aria-hidden="true">{[0, 1, 2].map((i) => <span key={i} className={`pip ${i < attemptsLeft ? "on" : ""}`} />)}</span>
          <span>{attemptsLeft} {attemptsLeft === 1 ? "attempt" : "attempts"} left</span>
        </div>
      )}
    </div>
  );
}

/** Name, position, teams, span and key statistics of a revealed player. Statistics count from 1999. */
export function PlayerFacts({ player }: { player: PlayerDetails }) {
  const cutoff = useMeta()?.default_cutoff;
  const teams = new Map<string, number[]>();
  for (const t of player.teams) teams.set(t.team_id, [...(teams.get(t.team_id) ?? []), t.season]);
  const reg = player.career.REG ?? {}, post = player.career.POST ?? {};
  const rows = labels.filter(([k]) => (reg[k] ?? 0) !== 0 || (post[k] ?? 0) !== 0);
  return (
    <div className="stack" style={{ gap: 12 }}>
      <h3 style={{ fontSize: "var(--t-h2)" }}>{player.name}</h3>
      <dl className="facts">
        <dt>Position</dt><dd>{player.position}{player.active ? ", active" : ", retired"}</dd>
        <dt>Seasons</dt><dd className="num">{player.first_season} to {player.last_season}</dd>
        <dt>Teams</dt><dd>{[...teams].map(([id, ss]) => `${id} ${Math.min(...ss)}${Math.max(...ss) > Math.min(...ss) ? `-${Math.max(...ss)}` : ""}`).join(", ")}</dd>
      </dl>
      {rows.length > 0 && (
        <TableWrap label="Key statistics">
          <table>
            <caption>Key statistics since 1999{cutoff ? `, through the ${cutoff} season` : ""}</caption>
            <thead><tr><th scope="col">Statistic</th><th scope="col" className="n">Regular season</th><th scope="col" className="n">Postseason</th></tr></thead>
            <tbody>{rows.map(([k, l]) => <tr key={String(k)}><th scope="row">{l}</th><td className="n">{(reg[k] ?? 0).toLocaleString()}</td><td className="n">{(post[k] ?? 0).toLocaleString()}</td></tr>)}</tbody>
          </table>
        </TableWrap>
      )}
    </div>
  );
}
