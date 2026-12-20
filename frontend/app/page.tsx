import Link from "next/link";
import { modes } from "@/lib/copy";

export default function Home() {
  return (
    <>
      <div className="stack" style={{ gap: 12 }}>
        <h1>NFL Trivia Engine</h1>
        <p>Trivia built from real nflverse data, from 1999 on. Pick a mode.</p>
      </div>
      <ul className="modes">
        {modes.map((m) => (
          <li key={m.href}>
            <Link href={m.href}><div className="card"><h2>{m.title}</h2><p className="muted">{m.text}</p><span className="chip" style={{ alignSelf: "flex-start" }}>Play</span></div></Link>
          </li>
        ))}
      </ul>
    </>
  );
}
