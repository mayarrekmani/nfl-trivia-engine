"use client";
import { useEffect, useState, type ImgHTMLAttributes, type ReactNode } from "react";

/** A linked player picture. A missing or broken one shows the drawing at once; the link is tried once more, quietly. */
export default function Photo({ url, fallback, ...img }: { url?: string | null; fallback: ReactNode } & ImgHTMLAttributes<HTMLImageElement>) {
  const [state, setState] = useState<{ url?: string | null; fails: number; ok: boolean }>({ url, fails: 0, ok: true });
  const { fails, ok } = state.url === url ? state : { fails: 0, ok: true };
  useEffect(() => {
    if (!url || ok || fails > 1) return;
    const again = new Image();
    again.referrerPolicy = "no-referrer";
    again.onload = () => setState({ url, fails, ok: true });
    const t = setTimeout(() => { again.src = url; }, 1500);
    return () => { clearTimeout(t); again.onload = null; };
  }, [url, ok, fails]);
  if (!url || !ok) return <>{fallback}</>;
  const fail = () => setState({ url, fails: fails + 1, ok: false });
  return (
    // Plain img on purpose: linked photos are never proxied, stored or optimised.
    // eslint-disable-next-line @next/next/no-img-element
    <img key={url} alt="" referrerPolicy="no-referrer" {...img} src={url} onError={fail}
      // a load can fail before hydration, when no error event reaches React
      ref={(el) => { if (el?.complete && el.naturalWidth === 0 && el.loading !== "lazy") fail(); }} />
  );
}
