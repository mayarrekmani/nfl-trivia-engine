"use client";
import AnswerInput from "@/components/AnswerInput";
import AnswerList, { announce } from "@/components/AnswerList";
import ChallengeCard from "@/components/ChallengeCard";
import ErrorPanel from "@/components/ErrorPanel";
import PlayerCard from "@/components/PlayerCard";
import Reveal from "@/components/Reveal";
import Scorebug from "@/components/Scorebug";
import SetupForm from "@/components/SetupForm";
import StatusMessage from "@/components/StatusMessage";
import { photoUrl } from "@/lib/api";
import { useGame } from "@/lib/useGame";

export default function Who() {
  const g = useGame("player_identification");
  const c = g.challenge;
  const playing = g.phase === "playing" && c;
  const ended = g.phase === "ended" && c;

  const flash = g.last && g.last.result !== "correct" ? g.tries.length : 0; // new key each wrong try restarts the flash

  return (
    <>
      <h1>Who&apos;s that player?</h1>
      <div className="sr-only"><StatusMessage>{playing ? `New round. ${c.prompt} ${c.rules_text}` : ""}</StatusMessage></div>
      {g.error && <ErrorPanel error={g.error} onRetry={g.error.status === 409 ? undefined : g.retry} />}
      {g.phase === "idle" && (
        <div className="play">
          <div className="a-challenge"><SetupForm key={JSON.stringify(g.settings)} mode="player_identification" initial={g.settings} busy={g.busy} onSubmit={(s) => g.generate(s)} /></div>
          <div className="a-side"><div className="a-score"><Scorebug stats={g.stats} difficulty={g.settings?.difficulty} /></div></div>
        </div>
      )}
      {g.phase === "loading" && !g.error && <ChallengeCard challenge={null} />}
      {(playing || ended) && (
        <div className="play">
          <div className="a-challenge"><ChallengeCard challenge={c} over={!!ended} offsetMs={g.offsetMs} onExpire={g.expire} /></div>
          {playing && (
            <div className="a-input stack">
              {c.choices?.length ? (
                <div className="stack" role="group" aria-label="Choose the player">
                  {c.choices.map((n) => <button key={n} type="button" className="btn ghost choice" disabled={g.busy} onClick={() => g.submit({ answer: n, label: n })}>{n}</button>)}
                </div>
              ) : <AnswerInput onSubmit={g.submit} busy={g.busy} flash={flash} />}
              <StatusMessage tone={g.last?.result === "correct" ? "ok" : g.last ? "bad" : undefined}>{g.last && announce(g.last, g.tries[0]?.label ?? "", c)}</StatusMessage>
              <div><button type="button" className="btn ghost" onClick={g.giveUp} disabled={g.busy}>Give up</button></div>
            </div>
          )}
          {ended && (
            <div className="a-input">
              <Reveal challengeId={c.challenge_id} reveal={g.reveal} headshotUrl={photoUrl(c)} nextBusy={g.busy} onNext={g.next} onAgain={g.reset}
                summary={g.named > 0 ? "You named the player." : g.expired ? "Time. The round is over." : "Here is who it was."} />
            </div>
          )}
          {playing && <div className="a-answers"><AnswerList tries={g.tries} challenge={c} /></div>}
          <div className="a-side">
            {playing && <div className="a-player"><PlayerCard headshotUrl={photoUrl(c)} attemptsLeft={c.attempts_left} /></div>}
            <div className="a-score"><Scorebug stats={g.stats} difficulty={c.difficulty} last={g.last} active /></div>
          </div>
        </div>
      )}
    </>
  );
}
