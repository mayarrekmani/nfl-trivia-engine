import type { Metadata } from "next";
import Link from "next/link";
import { headline, loadShare } from "@/lib/share";

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const s = await loadShare((await params).id);
  if (!s) return { title: "Result not found" };
  const title = headline(s);
  const description = `${s.day}. Play today's puzzle.`;
  return { title, openGraph: { title, description }, twitter: { card: "summary_large_image", title, description } };
}

export default async function SharedResult({ params }: Props) {
  const s = await loadShare((await params).id);
  return (
    <div className="card dream">
      <h1>{s ? `${s.score} of ${s.total}` : "Result not found"}</h1>
      <p>{s ? `${headline(s)}, ${s.day}.` : "This link does not work. It may be mistyped."}</p>
      <div><Link href="/daily" className="btn">Play today&apos;s puzzle</Link></div>
    </div>
  );
}
