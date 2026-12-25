"use client";
import { useState } from "react";
import { api, type ReportReason } from "@/lib/api";

const REASONS: [ReportReason, string][] = [["wrong_answer", "The answer is wrong"], ["bad_photo", "The photo is wrong or missing"], ["unclear", "The question is unclear"], ["other", "Something else"]];

/** Flag the question just answered. A fixed list, no typing. */
export default function ReportQuestion({ challengeId }: { challengeId: string }) {
  const [said, setSaid] = useState("");
  const send = (reason: ReportReason) => api.report(challengeId, reason).then(
    () => setSaid("Thanks. The report was saved."),
    () => setSaid("That did not send. Try again in a minute."),
  );
  return (
    <details className="report">
      <summary>Report this question</summary>
      {!said.startsWith("Thanks") && <div className="row">{REASONS.map(([value, text]) => <button key={value} type="button" className="btn ghost" onClick={() => void send(value)}>{text}</button>)}</div>}
      <p role="status">{said}</p>
    </details>
  );
}
