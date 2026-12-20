/** Always-mounted live region; swap its children to announce. kind "alert" is for errors. */
export default function StatusMessage({ children, kind = "status", tone }: { children?: React.ReactNode; kind?: "status" | "alert"; tone?: "ok" | "bad" }) {
  return <div role={kind} aria-live={kind === "alert" ? "assertive" : "polite"} className={`status ${tone ?? ""}`}>{children}</div>;
}
