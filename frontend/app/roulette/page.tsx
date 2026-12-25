"use client";
import { useEffect, useRef, useState } from "react";
import AnswerInput from "@/components/AnswerInput";
import AnswerList, { announce } from "@/components/AnswerList";
import ChallengeCard from "@/components/ChallengeCard";
import ErrorPanel from "@/components/ErrorPanel";
import Reveal from "@/components/Reveal";
import Scorebug from "@/components/Scorebug";
import SetupForm from "@/components/SetupForm";
import StatusMessage from "@/components/StatusMessage";
import { useGame } from "@/lib/useGame";
import { useCategories } from "@/components/roulette/data";
import RouletteCard from "@/components/roulette/RouletteCard";
import Wheel from "@/components/roulette/Wheel";

export default function Roulette() {
  const g = useGame("statistical_roulette");
  const cats = useCategories();
  const c = g.challenge;
  const playing = g.phase === "playing" && c;
  const ended = g.phase === "ended" && c;
  const [landed, setLanded] = useState<{ id: string; name: string } | null>(null);
  const input = useRef<HTMLDivElement>(null);
  const ready = !!c && (landed?.id === c.challenge_id || !!ended);

  // When the wheel stops, the card appears: announce it and put focus where the player types.
  useEffect(() => { if (playing && landed?.id === c.challenge_id) input.current?.querySelector("input")?.focus(); }, [landed, playing, c?.challenge_id]);

  const last = g.last && c ? announce(g.last, g.tries[0]?.label ?? "", c) : "";
  const flash = g.last && g.last.result !== "correct" ? g.tries.length : 0;
  const n = g.named;
  const summary = g.expired ? `Time. The round is over. You named ${n}.` : c?.round_type === "single" ? (n ? "You named a player who counts." : "No player counted.") : `You named ${n} ${n === 1 ? "player" : "players"}.`;

  return (
    <>
      <h1>Statistical Roulette</h1>
      <div className="sr-only"><StatusMessage>{playing && ready ? `Landed on ${landed?.name}. New challenge: ${c.prompt}` : ""}</StatusMessage></div>
      {g.error && <ErrorPanel error={g.error} onRetry={g.error.status === 409 ? undefined : g.retry} />}
      {g.phase === "idle" && (
        <div className="play">
          <div className="a-challenge"><SetupForm key={JSON.stringify(g.settings)} mode="statistical_roulette" initial={g.settings} busy={g.busy} onSubmit={(s) => g.generate(s)} /></div>
          <div className="a-side"><div className="a-score"><Scorebug stats={g.stats} difficulty={g.settings?.difficulty} /></div></div>
        </div>
      )}
      {g.phase === "loading" && !g.error && <ChallengeCard challenge={null} />}
      {(playing || ended) && (
        <div className="play r">
          {/* laid out but hidden while the wheel turns, so nothing moves when it lands */}
          <div className={`a-challenge ${ready ? "" : "waiting"}`}>
            <RouletteCard key={c.challenge_id} c={c} cats={cats} over={!!ended} offsetMs={g.offsetMs} onExpire={g.expire} />
          </div>
          {playing && (
            <div className={`a-input stack ${ready ? "" : "waiting"}`} ref={input}>
              <AnswerInput onSubmit={g.submit} busy={g.busy} flash={flash} />
              <StatusMessage tone={g.last?.result === "correct" ? "ok" : g.last ? "bad" : undefined}>{last}</StatusMessage>
              <div><button type="button" className="btn ghost" onClick={g.giveUp} disabled={g.busy}>{c.round_type === "unlimited" ? "End round" : "Give up"}</button></div>
            </div>
          )}
          {ended && <div className="a-input"><Reveal outcome={g.outcome} challengeId={c.challenge_id} reveal={g.reveal} nextBusy={g.busy} onNext={g.next} onAgain={g.reset} summary={summary} /></div>}
          {playing && ready && <div className="a-answers"><AnswerList tries={g.tries} challenge={c} /></div>}
          <div className="a-side">
            <div className="a-player">
              <Wheel key={c.challenge_id} kind={c.team ? "team" : "category"} value={c.team ? c.team.team_id : (c.stat_category ?? "")}
                onLanded={(name) => setLanded({ id: c.challenge_id, name })} />
            </div>
            <div className="a-score"><Scorebug stats={g.stats} difficulty={c.difficulty} last={g.last} active /></div>
          </div>
        </div>
      )}
    </>
  );
}
