"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Avatar from "@/components/avatar/Avatar";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { signedIn } from "@/lib/account";
import { api, ApiError, type Board } from "@/lib/api";
import { boardModes } from "@/lib/boards";
import { useMeta } from "@/lib/useMeta";
import ButtonLink from "@/components/ButtonLink";

/** Brings the player's own row into view when the board appears. */
const show = (row: HTMLTableRowElement | null) => row?.scrollIntoView({ block: "nearest" });

export default function Boards() {
  const [mode, setMode] = useState("daily");
  const [period, setPeriod] = useState<"daily" | "all">("daily");
  const [board, setBoard] = useState<Board | null>(null);
  const [anonymous, setAnonymous] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const latest = useRef(0);
  const features = useMeta()?.features;
  const [level, setLevel] = useState(""); // a filter, never the difficulty the player plays at

  const load = useCallback(async () => {
    const mine = ++latest.current;
    setBoard(null); setError(null); setAnonymous(!signedIn());
    try {
      const b = await api.board(mode, period, mode !== "daily" ? level || undefined : undefined);
      if (mine === latest.current) setBoard(b);
    } catch (e) {
      if (mine === latest.current) setError(e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry."));
    }
  }, [mode, period, level]);
  useEffect(() => { void load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  const you = board?.you;
  return (
    <>
      <div className="card">
        <div className="field"><label htmlFor="mode">Mode</label>
          <select id="mode" value={mode} onChange={(e) => setMode(e.target.value)}>
            {Object.entries(boardModes).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
        {features?.includes("difficulty") && mode !== "daily" && (
          <div className="field"><label htmlFor="level">Difficulty</label>
            <select id="level" value={level} onChange={(e) => setLevel(e.target.value)}>
              <option value="">All</option>
              {["easy", "medium", "hard", "expert"].map((d) => <option key={d} value={d}>{d[0].toUpperCase() + d.slice(1)}</option>)}
            </select></div>
        )}
        <fieldset>
          <legend>Period</legend>
          <div className="radios">
            {([["daily", "Daily"], ["all", "All-time"]] as const).map(([k, v]) => (
              <label key={k}><input type="radio" name="period" checked={period === k} onChange={() => setPeriod(k)} />{v}</label>
            ))}
          </div>
        </fieldset>
      </div>
      {mode === "daily" && <p className="small muted">Ultimate Run ranking: higher score, then fewer questions asked, then earlier finish. Days reset at midnight, Toronto time.</p>}
      {error && <ErrorPanel error={error} onRetry={load} />}
      {!board && !error && <Skeleton lines={5} />}
      {board && board.entries.length === 0 && <p className="empty">No scores {period === "daily" ? "today" : "yet"}. The first one takes the top spot.
        {period === "daily" && <> <button type="button" className="btn ghost" onClick={() => setPeriod("all")}>See all-time</button></>}</p>}
      {board && board.entries.length > 0 && (
        <TableWrap label="Leaderboard">
          <table>
            <thead><tr><th scope="col">Rank</th><th scope="col">Player</th><th scope="col">Points</th></tr></thead>
            <tbody>{board.entries.map((r) => (
              <tr key={r.username} ref={r.username === you?.username ? show : undefined} className={r.username === you?.username ? "mine" : undefined}>
                <td className="num">{r.rank}</td>
                <th scope="row">{r.avatar && <Avatar look={r.avatar} size={32} />} {r.username}{r.username === you?.username && " (you)"}</th>
                <td className="num">{r.score.toLocaleString("en-US")}</td>
              </tr>
            ))}</tbody>
          </table>
        </TableWrap>
      )}
      {you && <p>Your rank: <strong className="num">{you.rank}</strong> with <strong className="num">{you.score.toLocaleString("en-US")}</strong> points.</p>}
      {you && !!board?.around?.length && (
        <ul className="answers" aria-label="Around you">
          {board.around.map((r) => <li key={r.username} className={r.username === you.username ? "mine" : undefined}><span>#{r.rank} {r.username}{r.username === you.username && " (you)"}</span> <span className="end num">{r.score.toLocaleString("en-US")}</span></li>)}
        </ul>
      )}
      {anonymous && <div className="row"><p>Want to appear here?</p><ButtonLink href="/account">Log in or create an account</ButtonLink></div>}
    </>
  );
}
