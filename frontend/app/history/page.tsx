"use client";
import { useCallback, useEffect, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { api, ApiError, type LeaderboardEntry, type Mode, type SessionDetail } from "@/lib/api";
import { modes } from "@/lib/copy";
import { storedSessionId } from "@/lib/useGame";

const title = (m: Mode) => modes.find((x) => x.mode === m)?.title ?? m;

export default function History() {
  const [data, setData] = useState<{ sessions: SessionDetail[]; board: LeaderboardEntry[] } | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const load = useCallback(() => {
    setError(null);
    const ids = modes.map((m) => storedSessionId(m.mode)).filter((x): x is string => !!x);
    Promise.all([
      Promise.all(ids.map((id) => api.session(id).catch((e) => (e instanceof ApiError && e.status === 404 ? null : Promise.reject(e))))),
      api.leaderboard(10),
    ]).then(([s, board]) => setData({ sessions: s.filter((x): x is SessionDetail => !!x), board }), (e) => setError(e instanceof ApiError ? e : new ApiError(0, "Could not load history.")));
  }, []);
  useEffect(() => { load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  if (error) return <><h1>History</h1><ErrorPanel error={error} onRetry={load} /></>;
  if (!data) return <><h1>History</h1><div aria-busy="true"><Skeleton lines={5} /></div></>;
  const rounds = data.sessions.flatMap((s) => s.history).sort((a, b) => b.created_at.localeCompare(a.created_at));
  const total = data.sessions.reduce((a, s) => ({ score: a.score + s.stats.score, best: Math.max(a.best, s.stats.best_streak), correct: a.correct + s.stats.correct, attempts: a.attempts + s.stats.attempts }), { score: 0, best: 0, correct: 0, attempts: 0 });
  return (
    <>
      <h1>History</h1>
      <section className="stack" aria-labelledby="h-session">
        <h2 id="h-session">This session</h2>
        {rounds.length === 0 ? <p className="empty">No rounds yet. Play a mode and your rounds show up here.</p> : (
          <>
            <p className="num">Score {total.score}, best streak {total.best}, {total.correct} correct of {total.attempts} attempts.</p>
            <TableWrap label="Rounds played"><table>
              <caption>Rounds played in this browser session</caption>
              <thead><tr><th scope="col">Mode</th><th scope="col">Difficulty</th><th scope="col">Status</th><th scope="col">Answers</th><th scope="col" className="n">Points</th></tr></thead>
              <tbody>{rounds.map((r) => (
                <tr key={r.challenge_id}><th scope="row">{title(r.mode)}</th><td>{r.difficulty}</td><td>{r.status === "open" ? "Open" : "Finished"}</td>
                  <td>{r.answers.length ? r.answers.map((a) => `${a.submitted} (${a.result.replace("_", " ")})`).join(", ") : "None"}</td><td className="n">{r.points}</td></tr>
              ))}</tbody>
            </table></TableWrap>
          </>
        )}
      </section>
      <section className="stack" aria-labelledby="h-board">
        <h2 id="h-board">Local leaderboard</h2>
        {data.board.length === 0 ? <p className="empty">No scores yet. Finish a round to get on the board.</p> : (
          <TableWrap label="Leaderboard table"><table>
            <caption>Best sessions on this server, anonymous</caption>
            <thead><tr><th scope="col" className="n">Rank</th><th scope="col">Mode</th><th scope="col" className="n">Score</th><th scope="col" className="n">Best streak</th><th scope="col" className="n">Correct</th></tr></thead>
            <tbody>{data.board.map((e) => <tr key={e.rank}><td className="n">{e.rank}</td><th scope="row">{title(e.mode)}</th><td className="n">{e.score}</td><td className="n">{e.best_streak}</td><td className="n">{e.correct}/{e.attempts}</td></tr>)}</tbody>
          </table></TableWrap>
        )}
      </section>
    </>
  );
}
