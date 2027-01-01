"use client";
import { useMeta } from "@/lib/useMeta";
import External from "@/components/External";
import ButtonLink from "@/components/ButtonLink";

export default function SiteFooter() {
  const meta = useMeta();
  return (
    <footer>
      <div className="wrap">
        <span>Data from <External href="https://github.com/nflverse">nflverse</External></span>
        <span>A fan-made trivia game. Not affiliated with or endorsed by the NFL or any team.</span>
        <ButtonLink variant="quiet" href="/privacy" prefetch={false}>Privacy</ButtonLink>
        {meta && <span>Data updated {new Date(meta.imported_at).toLocaleDateString("en-US", { dateStyle: "medium" })}</span>}
      </div>
    </footer>
  );
}
