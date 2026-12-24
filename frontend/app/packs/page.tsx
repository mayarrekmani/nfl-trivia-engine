"use client";
import { useEffect, useRef, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { api, ApiError, type Opened, type Pack, type Shop } from "@/lib/api";
import { cue } from "@/lib/sound";
import Opening from "@/components/packs/Opening";
import { useMeta } from "@/lib/useMeta";
import { forgetOwned } from "@/lib/useOwned";

export default function Packs() {
  const features = useMeta()?.features;
  const [shop, setShop] = useState<Shop | null>(null);
  const [opened, setOpened] = useState<Opened | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const key = useRef<string | null>(null); // kept until the purchase answers, so a retry cannot pay twice
  const title = useRef<HTMLHeadingElement>(null); // the focus comes back here from the opening
  const load = () => { void api.shop().then((s) => { setShop(s); setError(null); }, (e: ApiError) => setError(e)); };
  useEffect(load, []);

  if (features && !features.includes("packs")) return <><h1>Packs</h1><p>Packs are not switched on yet.</p></>;
  if (!shop) return <div className="stack loading-page"><h1>Packs</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={4} />}</div>;

  const open = async (request: () => Promise<Opened>, refused?: () => void) => {
    setBusy(true);
    try {
      const got = await request();
      forgetOwned();
      setOpened(got);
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
    return open(async () => { const got = await api.buyPack(p.pack, key.current!); key.current = null; cue("buy"); return got; }, () => { key.current = null; });
  };
  return (
    <>
      <h1 ref={title} tabIndex={-1}>Packs</h1>
      <p role="status" className="coin-chip">Coins: <b>{shop.coins}</b></p>
      <p className="muted">Earn them by finishing rounds. Cards are never for sale for real money.</p>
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
      {opened && <Opening cards={opened.cards} onDone={() => { setOpened(null); title.current?.focus(); }} />}
      <ul className="shelf">
        {shop.packs.map((p) => (
          <li key={p.pack} className={`offer tier-${p.pack}`}>
            <div className="foil-pack" aria-hidden="true"><b>{p.title}</b><span>{p.size} cards</span></div>
            <h2>{p.title}</h2>
            <p><b>{p.price} coins</b>, {p.size} cards. {p.guarantee}. {p.series}.</p>
            <TableWrap label={`${p.title} pack odds`}><table>
              <caption className="small">Odds per card</caption>
              <thead><tr><th scope="col">Rarity</th><th scope="col" className="n">First card</th><th scope="col" className="n">Other cards</th></tr></thead>
              <tbody>{p.rarities.map((r, i) => <tr key={r}><th scope="row">{r}</th><td className="n">{p.first_card_odds[i]}%</td><td className="n">{p.odds[i]}%</td></tr>)}</tbody>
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
