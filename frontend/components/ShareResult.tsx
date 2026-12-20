"use client";
import { useState } from "react";
import { api, type Share } from "@/lib/api";

/** The spoiler-free result with a copy button; the link is made on the server from stored rounds. */
export default function ShareResult({ sessionId, kind, title, marks }: { sessionId: string; kind: Share["mode"]; title: string; marks: string }) {
  const [text, setText] = useState("");
  const [note, setNote] = useState("");

  const make = async () => {
    setNote("");
    try {
      const s = await api.share(sessionId, kind);
      const full = `${title} ${s.day}: ${s.score}/${s.total}\n${marks}\n${location.origin}/s/${s.id}`;
      setText(full);
      await navigator.clipboard.writeText(full).then(() => setNote("Copied."), () => setNote("Select the text to copy it."));
    } catch { setNote("Could not make the link. Try again."); }
  };

  return (
    <div className="stack">
      <p className="marks">{marks}</p>
      <div><button type="button" className="btn" onClick={make}>Copy result</button></div>
      {text && <textarea className="share-text" readOnly rows={5} value={text} aria-label="Result to share" />}
      <p role="status">{note}</p>
    </div>
  );
}
