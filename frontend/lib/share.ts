import { API_URL, type Share } from "./api";

/** Server side only: the stored result behind a share link, or null. */
export async function loadShare(id: string): Promise<Share | null> {
  try {
    const res = await fetch(`${API_URL}/share/${encodeURIComponent(id)}`, { next: { revalidate: 3600 } });
    return res.ok ? ((await res.json()) as Share) : null;
  } catch { return null; }
}

export const headline = (s: Share) =>
  `I got ${s.score}/${s.total} on the NFL Trivia Engine ${s.mode === "grid" ? "Daily Grid" : "Daily Challenge"}`;
