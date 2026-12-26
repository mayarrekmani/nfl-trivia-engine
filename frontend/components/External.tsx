import type { ReactNode } from "react";
import Icon from "./Icon";

/** The only text links: another site (credits, licences, data sources), marked as such. */
export default function External({ href, children }: { href?: string | null; children: ReactNode }) {
  return (
    <a className="ext" href={href ?? undefined} target="_blank" rel="noreferrer">
      {children}<Icon name="external" /><span className="sr-only"> (opens another site)</span>
    </a>
  );
}
