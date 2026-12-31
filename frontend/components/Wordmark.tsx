import { APP_NAME } from "@/lib/brand";

/** Original mark: a sideline down marker showing 4th down. */
export default function Wordmark({ size = 32 }: { size?: number }) {
  const [first, ...rest] = APP_NAME.split(" ");
  return (
    <span className="wordmark">
      <svg viewBox="0 0 32 32" width={size} height={size} aria-hidden="true">
        <path fillRule="evenodd" d="M5 1h22v22H5zM17.5 4 9 15.5V18h8.500v2.500H21V18h2.500v-3H21V4zM17.500 9.500V15H13.500z" />
        <path d="M14.500 23h3v6h-3zM9 29h14v2.500H9z" />
      </svg>
      <span>{first} <em>{rest.join(" ")}</em></span>
    </span>
  );
}
