"use client";
import { useEffect, useId, useRef, useState } from "react";
import { api, type SearchHit } from "@/lib/api";
import Icon from "./Icon";
import { useOwned } from "@/lib/useOwned";

export interface Answer { answer?: string; player_id?: string; label: string }

// on every render while open: the list grows after the search, and can start below the screen
const keepInView = (el: HTMLElement | null) => el?.scrollIntoView({ block: "nearest" });

/** Accessible combobox (ARIA 1.2 list autocomplete). Enter submits the highlighted option by player_id, or the typed text.
 *  `busy` blocks submits without disabling the input. `flash` is a counter: bump it to flash the border after a wrong answer. */
export default function AnswerInput({ onSubmit, disabled, busy, flash = 0, search = api.search, min = 2, label = "Your answer" }: {
  onSubmit: (a: Answer) => void; disabled?: boolean; busy?: boolean; flash?: number;
  search?: typeof api.search; min?: number; label?: string; // a mode may suggest only its own players
}) {
  const id = useId();
  const [text, setText] = useState("");
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [state, setState] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const abort = useRef<AbortController>(undefined);

  const box = useRef<HTMLDivElement>(null);
  const owned = useOwned(hits.length > 0);
  // Two-step 4px shake after a wrong answer; reduced motion gets the border flash only.
  useEffect(() => {
    if (flash > 0 && !matchMedia("(prefers-reduced-motion: reduce)").matches)
      box.current?.animate([{ transform: "translateX(-4px)" }, { transform: "translateX(4px)" }, { transform: "none" }], { duration: 160, easing: "steps(1)" });
  }, [flash]);

  useEffect(() => () => { clearTimeout(timer.current); abort.current?.abort(); }, []);

  const change = (v: string) => {
    setText(v); setActive(-1); setOpen(true);
    clearTimeout(timer.current); abort.current?.abort();
    if (v.trim().length < min) { setState("idle"); setHits([]); return; }
    setState("loading");
    timer.current = setTimeout(() => {
      const ctl = (abort.current = new AbortController());
      search(v.trim(), ctl.signal).then(
        (h) => { setHits(h); setState("done"); },
        (e) => { if (!ctl.signal.aborted) { setHits([]); setState("error"); } void e; },
      );
    }, 200);
  };
  const send = (a: Answer) => { if (busy) return; clearTimeout(timer.current); abort.current?.abort(); setText(""); setHits([]); setState("idle"); setOpen(false); setActive(-1); onSubmit(a); };
  const submit = () => {
    if (busy) return; // keep focus in the input while a submit is pending
    const h = hits[active];
    if (open && h) send({ player_id: h.player_id, label: h.name });
    else if (text.trim()) send({ answer: text.trim(), label: text.trim() });
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setActive((a) => Math.min(a + 1, hits.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, -1)); }
    else if (e.key === "Escape") setOpen(false);
    else if (e.key === "Enter") { e.preventDefault(); submit(); }
  };
  const showList = open && state !== "idle" && !disabled;
  const note = state === "loading" ? "Searching" : state === "error" ? "Search is down. You can still submit your answer." : state === "done" && !hits.length ? "No players match. Submit the text anyway." : "";

  return (
    <div className="combo">
      <label htmlFor={`${id}-in`}>{label}</label>
      <div className="row">
        <div className="box" ref={box} style={{ flex: 1 }}>
          <input
            id={`${id}-in`} type="text" role="combobox" aria-expanded={showList && hits.length > 0} aria-controls={`${id}-list`}
            aria-autocomplete="list" aria-activedescendant={active >= 0 ? `${id}-o${active}` : undefined}
            autoComplete="off" spellCheck={false} enterKeyHint="send" value={text} disabled={disabled}
            onChange={(e) => change(e.target.value)} onKeyDown={onKey} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}
          />
          {flash > 0 && <span key={flash} className="flash" aria-hidden="true" />}
          {showList && (
            <ul ref={(el) => keepInView(el)} id={`${id}-list`} role="listbox" aria-label="Matching players">
              {hits.map((h, i) => (
                <li key={h.player_id} id={`${id}-o${i}`} role="option" aria-selected={i === active} aria-posinset={i + 1} aria-setsize={hits.length}
                  onMouseDown={(e) => { e.preventDefault(); send({ player_id: h.player_id, label: h.name }); }}>
                  <span>{h.name}{owned.has(h.player_id) && <span className="has-card small">Card</span>}</span><span className="small num">{h.position}{h.first_season != null && `, ${h.first_season}-${h.last_season}`}</span>
                </li>
              ))}
              {note && <li role="presentation" className="hint">{state === "loading" && <Icon name="spinner" />}&nbsp;{note}</li>}
            </ul>
          )}
        </div>
        <button type="button" className="btn" disabled={disabled || busy || text.trim().length === 0} onClick={submit}>Submit answer</button>
      </div>
      <div className="sr-only" role="status" aria-live="polite">{note}</div>
    </div>
  );
}
