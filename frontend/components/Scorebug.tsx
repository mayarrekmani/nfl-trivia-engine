import type { Difficulty, Stats, ValidateResponse } from "@/lib/api";
import { multiplier } from "@/lib/copy";
import Icon from "./Icon";
import StatusMessage from "./StatusMessage";

/** Score, streak, correct/attempts; `last` shows the points just earned. Fixed to the bottom on phones. */
export default function Scorebug({ stats, difficulty, last, active, children }: { stats: Stats | null; difficulty?: Difficulty; last?: ValidateResponse | null; active?: boolean; children?: React.ReactNode }) {
  const s = stats ?? { score: 0, streak: 0, best_streak: 0, correct: 0, attempts: 0 };
  const m = difficulty ? multiplier[difficulty] : null;
  return (
    <section className="scorebug" aria-label="Scoreboard">
      <div><span className="k">Score</span><span className="v">{s.score}</span></div>
      <div><span className="k">Streak</span><span className="v"><Icon name="flame" />{s.streak}</span></div>
      <div><span className="k">Correct</span><span className="v">{s.correct}/{s.attempts}</span></div>
      {children}
      <div className="gain">
        <StatusMessage>
          {last?.result === "correct" ? `+${last.points}${m ? `, difficulty x${m}, streak ${s.streak}` : ""}` : !active && s.attempts === 0 ? "Start a round" : ""}
        </StatusMessage>
      </div>
    </section>
  );
}
