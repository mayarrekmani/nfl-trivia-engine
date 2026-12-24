"use client";
export default function HowToButton() {
  return <button type="button" className="btn ghost" onClick={() => window.dispatchEvent(new Event("howto"))}>How to play</button>;
}
