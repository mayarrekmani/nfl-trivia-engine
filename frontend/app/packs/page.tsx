"use client";
import { useEffect, useRef, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { api, ApiError, type Opened, type Pack, type Shop } from "@/lib/api";
import { cue } from "@/lib/sound";
import { useMeta } from "@/lib/useMeta";
import { forgetOwned } from "@/lib/useOwned";

export default function Packs() {
  const features = useMeta()?.features;
  const [shop, setShop] = useState<Shop | null>(null);
  const [opened, setOpened] = useState<Opened | null>(null);
  const [shown, setShown] = useState(0); // cards turned face up so far
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const key = useRef<string | null>(null); // kept until the purchase answers, so a retry cannot pay twice
  const load = () => { void api.shop().then((s) => { setShop(s); setError(null); }, (e: ApiError) => setError(e)); };
  useEffect(load, []);

  if (features && !features.includes("packs")) return <><h1>Packs</h1><p>Packs are not switched on yet.</p></>;
  if (!shop) return <><h1>Packs</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={4} />}</>;

  const open = async (request: () => Promise<Opened>, refused?: () => void) => {
    setBusy(true);
    try {
      const got = await request();
      forgetOwned();
      setOpened(got);
      // with setOpened: set after the refresh below, it would turn a skipped pack face down again
      const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      setShown(calm ? got.cards.length : 0);
      const fresh = await api.shop();
      setShop({ ...fresh, coins: got.coins });
      setError(null);
    } catch (e) {
      if (e instanceof ApiError && e.status < 500) refused?.(); // refused: nothing was charged
      setError(e as ApiError);
    }
    setBusy(false);
  };
  const buy = (p: Pack) => {
    key.current ??= crypto.randomUUID();
    return open(async () => { const got = await api.buyPack(p.pack, key.current!); key.current = null; return got; }, () => { key.current = null; });
  };
  const next = () => { cue("reveal"); setShown((n) => n + 1); };
  const left = opened ? opened.cards.length - shown : 0;

  return (
    <>
      <h1>Packs</h1>
      <p role="status">Coins: <b>{shop.coins}</b>. Earn them by finishing rounds. Rounds pay up to {shop.cap} coins a day; {shop.left} left today. Cards are never for sale for real money.</p>
      {error && <ErrorPanel error={error} onRetry={() => setError(null)} />}
      {(shop.waiting?.length ?? 0) > 0 && (
        <section aria-label="Free packs" className="stack">
          <h2>Waiting for you</h2>
          {shop.waiting!.map((w) => (
            <p key={w.id}>
              <button type="button" className="btn" disabled={busy} onClick={() => void open(() => api.openFree(w.id))}>Open your {w.title} pack</button>{" "}
              <span className="small">{w.size} cards, free</span>
            </p>
          ))}
        </section>
      )}
      {opened && (
        <section aria-label="Pack opened">
          <h2>Your pack</h2>
          <ul className="utiles pack-row">
            {opened.cards.map((c, i) => (
              <li key={i} data-name={i < shown ? c.display_name : undefined} className={i < shown ? `utile pack-card up ${c.rarity.toLowerCase()}` : "utile pack-card down"}>
                {i < shown ? <><b>{c.rating}</b> {c.display_name} <span className="small">{c.position}, {c.rarity}, {c.series}</span></> : <span className="small">Face down</span>}
              </li>
            ))}
          </ul>
          {left > 0 && <p><button type="button" className="btn" onClick={next}>Turn over next card</button> <button type="button" className="btn" onClick={() => setShown(opened.cards.length)}>Skip</button></p>}
          {left === 0 && <p>All cards are yours. <a href="/collection">Stick them in your album</a>.</p>}
        </section>
      )}
      <ul className="utiles">
        {shop.packs.map((p) => (
          <li key={p.pack} className="utile">
            <h2>{p.title}</h2>
            <p><b>{p.price} coins</b>, {p.size} cards. {p.guarantee}. {p.series}.</p>
            <TableWrap label={`${p.title} pack odds`}><table>
              <caption className="small">Odds per card</caption>
              <thead><tr><td />{p.rarities.map((r) => <th scope="col" key={r}>{r}</th>)}</tr></thead>
              <tbody>
                <tr><th scope="row">First card</th>{p.first_card_odds.map((o, i) => <td key={i}>{o}%</td>)}</tr>
                <tr><th scope="row">Other cards</th>{p.odds.map((o, i) => <td key={i}>{o}%</td>)}</tr>
              </tbody>
            </table></TableWrap>
            <button type="button" className="btn" disabled={busy || shop.coins < p.price} onClick={() => void buy(p)}>
              {shop.coins < p.price ? `Need ${p.price - shop.coins} more coins` : `Buy for ${p.price} coins`}
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
