import { APP_NAME } from "@/lib/brand";

/** Original mark: five players in a huddle around an arrow pointing up. */
export default function Wordmark({ size = 32 }: { size?: number }) {
  const [first, ...rest] = APP_NAME.split(" ");
  return (
    <span className="wordmark">
      <svg viewBox="0 0 32 32" width={size} height={size} aria-hidden="true">
        {[[16, 4], [27.4, 12.3], [23, 25.7], [9, 25.7], [4.6, 12.3]].map(([x, y]) => <circle key={`${x}-${y}`} cx={x} cy={y} r="3.6" />)}
        <path d="M16 10l6 7h-3.5v6h-5v-6H10z" />
      </svg>
      <span>{first} <em>{rest.join(" ")}</em></span>
    </span>
  );
}
