"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import PlayingCard from "@/components/PlayingCard";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { api, ApiError, type CardBook, type Completion } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import ButtonLink from "@/components/ButtonLink";

function Progress({ title, rows }: { title: string; rows: Completion[] }) {
  return (
    <TableWrap label={title}><table>
      <caption>{title}</caption>
      <thead><tr><th scope="col">Name</th><th scope="col" className="n">Cards</th><th scope="col" className="n">Complete</th></tr></thead>
      <tbody>{rows.map((r) => <tr key={r.key}><th scope="row">{r.key}</th><td className="n">{r.owned}/{r.total}</td><td className="n">{r.total ? Math.floor((100 * r.owned) / r.total) : 0}%</td></tr>)}</tbody>
    </table></TableWrap>
  );
}

export default function Cards() {
  const features = useMeta()?.features;
  const off = features && !(features.includes("arcade") && features.includes("cards"));
  const [book, setBook] = useState<CardBook | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const load = () => api.cards().then((b) => { setBook(b); setError(null); }, (e: ApiError) => setError(e));
  useEffect(() => { void load(); }, []);
  // nothing was earned before packs: the Collection is the page they are looking for
  const router = useRouter();
  useEffect(() => { if (book && !book.cards.length) router.replace("/collection"); }, [book, router]);

  if (off) return <><h1>Cards</h1><p>Player cards are not switched on yet.</p></>;
  if (!book) return <><h1>Cards</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</>;
  const groups = book.positions.filter((p) => p.owned > 0);
  return (
    <>
      <h1>Cards: {book.cards.length}</h1>
      <p>Cards now come from packs. This book keeps the ones you earned before.</p>
      <div><ButtonLink href="/packs">Go to Packs</ButtonLink></div>
      <div className="stack">
        {book.cards.length > 0 && (
          <section aria-labelledby="recent-h"><h2 id="recent-h">Earned before packs</h2>
            <div className="pcards">{book.cards.slice(0, 4).map((c) => <PlayingCard key={c.player_id} card={c} />)}</div></section>
        )}
        {groups.map((g) => (
          <details key={g.key} className="card">
            <summary>{g.key}: {g.owned} of {g.total}</summary>
            <div className="pcards">{book.cards.filter((c) => c.position === g.key).map((c) => <PlayingCard key={c.player_id} card={c} />)}</div>
          </details>
        ))}
        <Progress title="By position" rows={book.positions} />
        <Progress title="By team" rows={book.teams} />
      </div>
    </>
  );
}
