"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import AnswerInput, { type Answer } from "@/components/AnswerInput";
import { confetti } from "@/components/arcade/Arcade";
import ButtonLink from "@/components/ButtonLink";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import Timer from "@/components/Timer";
import { api, ApiError, type RollAttempt, type RollBoard, type RollCall, type RollChoice } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { cue } from "@/lib/sound";

const asError = (e: unknown) => (e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry."));
const dayName = (day: string) => new Date(`${day}T12:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" });

export default function RollCallPage() {
  const [over, setOver] = useState<RollCall | null>(null);
  const [run, setRun] = useState<RollAttempt | null>(null);
  const [offset, setOffset] = useState(0);
  const [choices, setChoices] = useState<RollChoice[]>([]);
  const [note, setNote] = useState("");
  const [flash, setFlash] = useState(0);
  const [row, setRow] = useState(0); // correct names in a row
  const [board, setBoard] = useState<RollBoard | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const finale = useRef<HTMLCanvasElement>(null);
  const entry = useRef<HTMLDivElement>(null);

  // answers can return out of order: never step back to an older view of the same attempt
  const show = useCallback((a: RollAttempt) => {
    setOffset(Date.parse(a.server_now) - Date.now());
    setRun((old) => (old && old.id === a.id && (old.done || old.found > a.found) && !a.done ? old : a));
  }, []);
  const load = useCallback(async () => {
    try {
      const o = await api.rollcall();
      setOver(o); setError(null); setRun(null); setChoices([]); setNote(""); setRow(0);
      if (o.attempt) show(o.attempt);
    } catch (e) { setError(asError(e)); }
  }, [show]);
  useEffect(() => { void load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  const running = !!run && !run.done, done = !!run?.done, id = run?.id;
  const full = done && run!.found === run!.total;
  useEffect(() => { if (running) entry.current?.querySelector("input")?.focus(); }, [running, id]);
  const played = useRef(false); // the ending is celebrated only when it happened on this screen
  useEffect(() => {
    if (running) played.current = true;
    if (!done) return;
    api.rollcallBoard().then(setBoard, () => {});
    if (!played.current) return;
    played.current = false;
    window.dispatchEvent(new Event("account")); // coins and XP in the header
    cue(full ? "levelup" : "end");
    if (full && finale.current) confetti(finale.current);
  }, [running, done, full]);

  const start = async (day?: string) => {
    setBusy(true);
    try { setBoard(null); setNote(""); setRow(0); setRun(null); show(await api.rollcallStart(day)); setError(null); }
    catch (e) { setError(asError(e)); }
    setBusy(false);
  };
  const finish = useCallback(async () => {
    if (!id) return;
    try { show(await api.rollcallFinish(id)); setChoices([]); setNote(""); }
    catch (e) { setError(asError(e)); }
  }, [id, show]);
  // a moment after zero, so a name sent on the last second still lands
  const timeUp = useCallback(() => { setTimeout(() => void finish(), 700); }, [finish]);

  const say = async (a: Answer) => {
    if (!run) return;
    setChoices([]);
    try {
      const r = await api.rollcallGuess(run.id, a.player_id ? { player_id: a.player_id } : { text: a.answer });
      show(r.attempt);
      if (r.result === "correct") {
        setRow(row + 1);
        setNote(row + 1 > 2 ? `Yes. ${row + 1} in a row.` : "Yes. That one is on the list.");
        cue((row + 1) % 3 === 0 ? "streak" : "correct", true); // no banner: it would hide the count
      } else if (r.result === "choose") {
        setChoices(r.choices ?? []);
        setNote("More than one player has that name. Pick one.");
      } else if (r.result === "vague") setNote("Too many players have that name. Add a first name.");
      else if (r.result === "repeat") setNote("You already said that one.");
      else { setRow(0); setFlash((f) => f + 1); setNote("Not on the list."); cue("wrong", true); }
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) void finish();
      else setNote(asError(e).message);
    }
  };

  const share = async () => {
    const text = `${APP_NAME} Roll Call ${run!.day}: ${run!.found}/${run!.total} found, ${run!.score} points\n${location.origin}/rollcall`;
    await navigator.clipboard.writeText(text).then(() => setNote("Result copied."), () => setNote(text));
  };

  if (!over) return error ? <ErrorPanel error={error} onRetry={load} /> : <div aria-busy="true"><Skeleton lines={4} height={40} /></div>;

  const paid = run?.paid;
  return (
    <div className="stack rollcall">
      <h1>Roll Call</h1>
      {error && <ErrorPanel error={error} onRetry={load} />}

      {!run && (
        <section className="rc-card" aria-labelledby="rc-title">
          <h2 id="rc-title">{over.title}</h2>
          <p className="num">{over.total} names to find in {over.seconds} seconds. {over.difficulty}.</p>
          <p className="muted">Type every name you know. A last name is enough when only one player has it. Wrong guesses cost nothing. You get one ranked try a day.</p>
          <div className="row"><button type="button" className="btn" disabled={busy} aria-busy={busy} onClick={() => start()}>Start the clock</button></div>
        </section>
      )}

      {run && (
        <>
          <h2 className="rc-title">{run.title}{!run.ranked && <span className="muted small"> Practice, {dayName(run.day)}</span>}</h2>
          {running && (
            <div className="rc-play" ref={entry}>
              <div className="rc-meter">
                <p className="num"><strong>{run.found}</strong> of {run.total} found</p>
                <p className="num">{run.score} points</p>
                <Timer key={run.id} startsAt={new Date(Date.parse(run.ends_at) - run.seconds * 1000).toISOString()} endsAt={run.ends_at} offsetMs={offset} onExpire={timeUp} />
              </div>
              <AnswerInput key={run.id} label="Player name" onSubmit={say} flash={flash} />
              {choices.length > 0 && (
                <div className="row" role="group" aria-label="Which player?">
                  {choices.map((c) => (
                    <button key={c.player_id} type="button" className="btn ghost" onClick={() => say({ player_id: c.player_id, label: c.name })}>
                      {c.name}, {c.position}{c.first_season != null && ` ${c.first_season}-${c.last_season}`}
                    </button>
                  ))}
                </div>
              )}
              <div className="rc-foot">
                <p role="status">{note}</p>
                <button type="button" className="btn quiet" onClick={finish}>Give up</button>
              </div>
            </div>
          )}

          {done && (
            <section className="rc-card" aria-labelledby="rc-end">
              <h2 id="rc-end" className="num">{full ? "Full list!" : `${run.found} of ${run.total} found`}</h2>
              <p className="num">{run.score} points.{paid ? ` You earned ${paid.coins} coins and ${paid.xp} XP.` : run.ranked ? "" : " Practice is unranked and pays nothing."}</p>
              <p className="small muted">{run.rule} Source: {run.source}.</p>
              <div className="row">
                {run.ranked && <button type="button" className="btn" onClick={share}>Share result</button>}
                <ButtonLink href="#rc-board" variant="ghost">Leaderboard</ButtonLink>
                {!run.ranked && <button type="button" className="btn ghost" onClick={load}>Back to today</button>}
              </div>
              <p role="status">{note}</p>
            </section>
          )}

          <ol className="rc-slots" aria-label="The list">
            {run.slots.map((s, i) => (
              <li key={i} className={s.name ? (s.missed ? "missed" : "got") : ""}>
                <span className="small">{s.hint}</span>
                <span className="rc-name">{s.name ?? <span className="sr-only">not found yet</span>}</span>
                {s.missed && <span className="small">Missed</span>}
              </li>
            ))}
          </ol>
        </>
      )}

      {done && board && (
        <section id="rc-board" className="rc-boards" aria-label="Roll Call leaderboard">
          {([["today", "Today"], ["all", "All time"]] as const).map(([key, title]) => (
            <div key={key}>
              <h3>{title}</h3>
              {board[key].length === 0 ? <p className="muted">No scores yet.</p> : (
                <ol className="rc-ranks">
                  {board[key].map((r) => <li key={r.rank} className={r.you ? "you" : ""}><span className="num">{r.rank}</span><span>{r.name}{r.you && " (you)"}</span><span className="num">{r.score}</span></li>)}
                </ol>
              )}
              {!board.signed_in && key === "today" && <p className="small muted">Sign in to appear here.</p>}
            </div>
          ))}
        </section>
      )}

      {!running && (
        <details className="rc-past">
          <summary className="btn quiet">Practice a past list</summary>
          <p className="small muted">Unranked, no rewards.</p>
          <div className="row">
            {over.archive.map((d) => <button key={d} type="button" className="btn ghost num" disabled={busy} onClick={() => start(d)}>{dayName(d)}</button>)}
          </div>
        </details>
      )}
      <canvas ref={finale} className="confetti" aria-hidden="true" />
    </div>
  );
}
