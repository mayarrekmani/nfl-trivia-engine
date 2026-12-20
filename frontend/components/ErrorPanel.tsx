import type { ApiError } from "@/lib/api";
import Icon from "./Icon";

/** Error with a retry button. role=alert announces it. */
export default function ErrorPanel({ error, onRetry }: { error: ApiError | Error | string; onRetry?: () => void }) {
  const text = typeof error === "string" ? error : error.message;
  return (
    <div className="error" role="alert">
      <Icon name="warning" />
      <p>{text}</p>
      {onRetry && <button type="button" className="btn ghost" onClick={onRetry}>Try again</button>}
    </div>
  );
}
