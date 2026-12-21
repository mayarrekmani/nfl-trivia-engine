import type { Quest } from "@/lib/api";

/** Today's three quests and the week's one, each with its bar. */
export default function Quests({ quests }: { quests: Quest[] }) {
  return (
    <ul className="quests">
      {quests.map((q) => (
        <li key={q.title}>
          <span>{q.title}{q.value >= q.goal ? " (done)" : ""}</span>
          <span className="small muted num">{q.value}/{q.goal}, {q.xp} XP</span>
          <progress max={q.goal} value={q.value} aria-label={q.title} />
        </li>
      ))}
    </ul>
  );
}
