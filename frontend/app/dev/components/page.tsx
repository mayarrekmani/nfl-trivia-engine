import { notFound } from "next/navigation";
import XpBar from "@/components/arcade/XpBar";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import type { Progress } from "@/lib/api";

/** Every shared component in each state, for review. Never part of the live site (R912). */
export default function Components() {
  if (process.env.NODE_ENV === "production" && process.env.NEXT_PUBLIC_DEV_PAGES !== "1") notFound();
  return (
    <>
      <h1>Components</h1>
      <section className="card" aria-labelledby="c-buttons">
        <h2 id="c-buttons">Buttons</h2>
        <div className="row">
          <button type="button" className="btn">Primary</button>
          <button type="button" className="btn ghost">Secondary</button>
          <button type="button" className="btn" disabled>Disabled</button>
          <button type="button" className="btn" aria-busy="true" aria-disabled="true">Loading</button>
        </div>
      </section>
      <section className="card over" aria-labelledby="c-panels">
        <h2 id="c-panels">Panel, badge and chip</h2>
        <p><span className="badge">Claimed</span> <span className="chip">Lives 2 of 3</span></p>
      </section>
      <section className="card" aria-labelledby="c-menus">
        <h2 id="c-menus">Menu and modal</h2>
        <details><summary>Menu</summary><p>Menu content</p></details>
        <dialog open style={{ position: "static", maxWidth: "100%" }} aria-label="Example dialog"><form method="dialog"><button className="btn">Close</button></form></dialog>
      </section>
      <section className="card" aria-labelledby="c-progress">
        <h2 id="c-progress">Progress</h2>
        <XpBar p={{ level_xp: 40, level_need: 100 } as Progress} />
        <ul className="goals"><li><span>A goal</span><progress max={5} value={2} aria-label="A goal" /><span className="num small">2/5</span></li></ul>
      </section>
      <section className="card" aria-labelledby="c-states">
        <h2 id="c-states">Loading, empty and error</h2>
        <Skeleton lines={3} />
        <p className="empty">Nothing here yet.</p>
        <ErrorPanel error="Could not reach the game server." />
      </section>
    </>
  );
}
