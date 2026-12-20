"use client";
import Link from "next/link";
import { useModes } from "@/lib/useModes";

export default function ModeList() {
  return (
    <ul className="modes">
      {useModes().map((m) => (
        <li key={m.href}>
          <Link href={m.href}><div className="card"><h2>{m.title}</h2><p className="muted">{m.text}</p><span className="chip" style={{ alignSelf: "flex-start" }}>Play</span></div></Link>
        </li>
      ))}
    </ul>
  );
}
