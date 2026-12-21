"use client";
import { useEffect, useState } from "react";
import AnswerInput from "@/components/AnswerInput";
import AnswerList, { announce } from "@/components/AnswerList";
import ChallengeCard from "@/components/ChallengeCard";
import ErrorPanel from "@/components/ErrorPanel";
import Reveal from "@/components/Reveal";
import Scorebug from "@/components/Scorebug";
import SetupForm from "@/components/SetupForm";
import StatusMessage from "@/components/StatusMessage";
import Wheel from "@/components/wheels/Wheel";
import "@/components/wheels/wheels.css";
import { api, type Category, type Challenge, type Keep, type Settings, type Team } from "@/lib/api";
import { useGame } from "@/lib/useGame";
import { useMeta } from "@/lib/useMeta";

type WK = "team" | "player" | "position" | "season" | "category" | "difficulty";
const WHEELS: { k: WK; label: string }[] = [
  { k: "team", label: "Team" }, { k: "player", label: "Player" }, { k: "position", label: "Position" },
  { k: "season", label: "Season" }, { k: "category", label: "Category" }, { k: "difficulty", label: "Difficulty" },
];
const DIFFS = ["Easy", "Medium", "Hard", "Expert"];
const cap = (s: string) => s[0].toUpperCase() + s.slice(1);

/** The value each wheel landed on, and what `keep` needs to hold it. Players are kept by ID, never by name. */
function read(c: Challenge, cats: Category[]): Record<WK, { text: string; keep: string | number } | null> {
  const cat = cats.find((x) => x.key === c.stat_category);
  return {
    team: c.team ? { text: c.team.name, keep: c.team.team_id } : null,
    player: c.reference_player?.player_id ? { text: c.reference_player.name, keep: c.reference_player.player_id } : null,
    position: c.position ? { text: c.position, keep: c.position } : null,
    season: c.season != null ? { text: String(c.season), keep: c.season } : null,
    category: c.stat_category ? { text: cat?.label ?? cap(c.stat_category.replaceAll("_", " ")), keep: c.stat_category } : null,
    difficulty: { text: cap(c.difficulty), keep: c.difficulty },
  };
}

export default function Wheels() {
  const g = useGame("random_generator");
  const meta = useMeta();
  const [teams, setTeams] = useState<Team[]>([]);
  const [cats, setCats] = useState<Category[]>([]);
  const [locks, setLocks] = useState<WK[]>([]);
  const [spun, setSpun] = useState<WK[]>(WHEELS.map((w) => w.k)); // wheels the latest request moves
  const [cfg, setCfg] = useState<Partial<Settings>>({}); // the server keeps overrides per call, so every request resends the setup
  const [action, setAction] = useState<WK | "spin">("spin");
  const [view, setView] = useState<{ id: string; n: number; spun: WK[]; cur: ReturnType<typeof read> | null; prev: ReturnType<typeof read> | null }>({ id: "", n: 0, spun, cur: null, prev: null });
  const c = g.challenge;
  const playing = g.phase === "playing" && c;
  const ended = g.phase === "ended" && c;

  useEffect(() => { api.teams().then(setTeams, () => {}); api.categories().then(setCats, () => {}); }, []);
  const vals = c ? read(c, cats) : null;
  if (c && c.challenge_id !== view.id) setView({ id: c.challenge_id, n: view.n + 1, spun, cur: vals, prev: view.cur });
  const ALL = WHEELS.map((w) => w.k);
  const val = (k: WK) => (vals?.[k] ? { [k]: vals[k]!.keep } : undefined) as Keep | undefined;
  /** Spin with the given wheels kept (and optionally a value to avoid). Resolves to the error, or null. */
  const request = (keepKeys: WK[], act: WK | "spin", over = cfg, avoid?: Keep) => {
    setCfg(over);
    const keep: Keep = {};
    if (vals) for (const k of keepKeys) if (vals[k]) (keep as Record<string, string | number>)[k] = vals[k]!.keep;
    setAction(act); setSpun(ALL.filter((k) => !keepKeys.includes(k)));
    return g.generate(over, Object.keys(keep).length ? keep : undefined, avoid);
  };
  const respin = () => request(locks, "spin");
  /** Reroll one wheel to a different value. Widens step by step; locked wheels never move. */
  const reroll = async (k: WK) => {
    const partner = k === "position" ? "category" : k === "category" ? "position" : null;
    const free = (...ks: (WK | null)[]) => ks.filter((x): x is WK => !!x && !locks.includes(x));
    const steps = [[k, ...free(k === "player" ? null : "player")], [k, ...free(k === "player" ? null : "player", partner)], [k, ...ALL.filter((x) => x !== k && !locks.includes(x))]];
    const seen = new Set<string>();
    for (const released of steps) {
      const id = [...new Set(released)].sort().join();
      if (seen.has(id)) continue;
      seen.add(id);
      const err = await request(ALL.filter((x) => !released.includes(x)), k, cfg, val(k));
      if (!err) return;
      if (!(err.status === 409 && err.detail === "no_valid_combination")) return; // a network or server error: show it as is
    }
  };
  const toggle = (k: WK) => setLocks((l) => (l.includes(k) ? l.filter((x) => x !== k) : [...l, k]));

  const range = cfg.season_range ?? [meta?.seasons[0] ?? 1999, meta?.default_cutoff ?? 2025];
  const items: Record<WK, string[]> = {
    team: teams.map((t) => t.name), player: [],
    position: [...new Set(cats.flatMap((x) => x.position_groups))],
    season: (meta?.seasons ?? []).filter((s) => s >= range[0] && s <= range[1]).map(String),
    category: cats.map((x) => x.label), difficulty: DIFFS,
  };

  const noCombo = g.error?.status === 409 && g.error.detail === "no_valid_combination";
  const lockNames = locks.map((k) => WHEELS.find((w) => w.k === k)!.label.toLowerCase());
  const answered = (g.tries.length > 0);
  const flash = g.last && g.last.result !== "correct" ? g.tries.length : 0;
  const moved = view.cur && view.prev ? WHEELS.filter((w) => view.prev![w.k]?.text !== view.cur![w.k]?.text) : null;
  const summary = c && vals ? (moved
    ? `${moved.length ? `Moved: ${moved.map((w) => `${w.label.toLowerCase()} ${vals[w.k]?.text}`).join(", ")}` : "No wheel changed"}. New challenge: ${c.prompt}`
    : `Landed on ${WHEELS.map((w) => `${w.label.toLowerCase()} ${vals[w.k]?.text}`).join(", ")}.`) : "";
  const cat = cats.find((x) => x.key === c?.stat_category);
  const statLabel = c?.stat_category ? `${(cat?.label ?? c.stat_category.replaceAll("_", " ")).toLowerCase()}${c.scope === "season" ? ` in ${c.season}` : c.season_range ? `, career ${c.season_range[0]} to ${c.season_range[1]}` : ""}` : undefined;

  return (
    <div className="stack nodiff">
      <h1>NFL Roulette</h1>
      <div className="sr-only"><StatusMessage>{summary}</StatusMessage></div>
      {g.error && !noCombo && <ErrorPanel error={g.error} onRetry={g.retry} />}
      {noCombo && (
        <div className="error" role="alert">
          <p>
            {action === "spin"
              ? lockNames.length
                ? `No challenge fits the locked ${lockNames.join(", ")}. Release a lock, then spin again. Team and season locks narrow the pool most.`
                : "No challenge fits these settings. Widen the season range or include the postseason, then spin again."
              : lockNames.length
                ? `No other ${action} fits with your locked ${lockNames.join(", ")}. Release a lock, then reroll again.`
                : `No other ${action} gives a valid challenge with these settings. Reroll another wheel or respin.`}
            {playing ? " Your current challenge is still open." : ""}
          </p>
          {lockNames.length > 0 && <button type="button" className="btn ghost" onClick={() => setLocks([])}>Release all locks</button>}
        </div>
      )}
      {g.phase === "idle" && (
        <div className="play">
          <div className="a-challenge"><SetupForm key={JSON.stringify(g.settings)} mode="random_generator" initial={g.settings} busy={g.busy} submitLabel="Spin" onSubmit={(s) => request([], "spin", { ...s, difficulty: "random" })} /></div>
          <div className="a-side"><div className="a-score"><Scorebug stats={g.stats} /></div></div>
        </div>
      )}
      {g.phase === "loading" && !g.error && <ChallengeCard challenge={null} />}
      {(playing || ended) && vals && (
        <>
          <section className="stack" aria-label="Wheels">
            <div className="wheels">
              {WHEELS.map((w, i) => (
                <Wheel key={w.k} label={w.label} value={vals[w.k]?.text ?? "None"} items={items[w.k]} spin={view.n} idx={i} animate={view.spun.includes(w.k)}
                  locked={locks.includes(w.k)} canReroll={!!playing && !answered} busy={g.busy} onLock={() => toggle(w.k)} onReroll={() => reroll(w.k)} />
              ))}
            </div>
            <div className="wheelbar">
              <button type="button" className="btn" aria-disabled={!playing || answered || g.busy} onClick={() => playing && !answered && !g.busy && respin()}>Respin unlocked wheels</button>
              <p className="muted small">{ended ? "Round over. Lock the wheels you want to keep, then choose Next round."
                : answered ? "Rerolls closed after your first answer. Finish the round, then use Next round."
                : "Rerolling or respinning ends this round with no points and resets your streak. It closes after your first answer. The player wheel follows the other wheels unless you lock it."}</p>
            </div>
          </section>
          <div className="play">
            <div className="a-challenge"><ChallengeCard challenge={{ ...c, eligible_count: null }} statLabel={statLabel} over={!!ended} offsetMs={g.offsetMs} onExpire={g.expire} /></div>
            {playing && (
              <div className="a-input stack">
                <AnswerInput onSubmit={g.submit} busy={g.busy} flash={flash} />
                <StatusMessage tone={g.last?.result === "correct" ? "ok" : g.last ? "bad" : undefined}>{g.last && announce(g.last, g.tries[0]?.label ?? "", c)}</StatusMessage>
                <div><button type="button" className="btn ghost" onClick={g.giveUp} disabled={g.busy}>Give up</button></div>
              </div>
            )}
            {ended && (
              <div className="a-input">
                <Reveal challengeId={c.challenge_id} reveal={g.reveal} nextBusy={g.busy} onNext={() => request(locks, "spin")} onAgain={g.reset}
                  summary={g.named > 0 ? "You named a player who fits." : g.expired ? "Time. The round is over." : "Here are the best answers."} />
              </div>
            )}
            {playing && <div className="a-answers"><AnswerList tries={g.tries} challenge={c} /></div>}
            <div className="a-side"><div className="a-score"><Scorebug stats={g.stats} difficulty={c.difficulty} last={g.last} active /></div></div>
          </div>
        </>
      )}
    </div>
  );
}
