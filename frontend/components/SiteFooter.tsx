"use client";
import { useMeta } from "@/lib/useMeta";
import External from "@/components/External";

export default function SiteFooter() {
  const meta = useMeta();
  return (
    <footer>
      <div className="wrap">
        <span>Data from <External href="https://github.com/nflverse">nflverse</External></span>
        <span>Unofficial fan project. Not affiliated with the NFL, its teams, players or EA SPORTS.</span>
        {meta && <span>Data updated {new Date(meta.imported_at).toLocaleDateString("en-US", { dateStyle: "medium" })}</span>}
      </div>
    </footer>
  );
}
