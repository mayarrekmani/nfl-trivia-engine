"use client";
import { useState } from "react";

/** A player's picture in a circle; a drawn silhouette when there is none or the link is dead. */
export default function Face({ url, alt = "" }: { url?: string | null; alt?: string }) {
  const [broken, setBroken] = useState<string | null>(null);
  if (url && broken !== url)
    // eslint-disable-next-line @next/next/no-img-element
    return <img className="face" src={url} alt={alt} loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(url)} />;
  return (
    <svg className="face" viewBox="0 0 40 40" role={alt ? "img" : undefined} aria-label={alt || undefined} aria-hidden={alt ? undefined : true}>
      <circle cx="20" cy="15" r="8" /><path d="M5 40c0-10 7-15 15-15s15 5 15 15z" />
    </svg>
  );
}
