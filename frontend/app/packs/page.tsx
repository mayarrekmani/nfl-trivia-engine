"use client";
import { PLAY } from "@/lib/brand";
import { useEffect, useRef, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { api, ApiError, type Opened, type Pack, type Shop } from "@/lib/api";
import { cue } from "@/lib/sound";
import Opening from "@/components/packs/Opening";
import { useMeta } from "@/lib/useMeta";
import { forgetOwned } from "@/lib/useOwned";
import ButtonLink from "@/components/ButtonLink";

const NO_ASK = "huddle-buy-without-asking";
const PAID = "huddle-paid-pack"; // the key of a purchase whose cards have not been seen (R933)

export default function Packs() {
  const features = useMeta()?.features;
  const [shop, setShop] = useState<Shop | null>(null);
  const [opened, setOpened] = useState<Opened | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const key = useRef<{ pack: string; key: string } | null>(null); // kept until the purchase answers, so a retry cannot pay twice
  const title = useRef<HTMLHeadingElement>(null); // the focus comes back here from the opening
  const load = () => { void api.shop().then((s) => { setShop(s); setError(null); }, (e: ApiError) => setError(e)); };
  useEffect(load, []);
  const [unseen, setUnseen] = useState<Opened | null>(null);
  useEffect(() => {
    const k = localStorage.getItem(PAID);
    if (k) api.paidPack(k).then(setUnseen, (e: ApiError) => { if (e.status === 404) localStorage.removeItem(PAID); });
  }, []);

  const [asking, setAsking] = useState<Pack | null>(null);
  const [ask, setAsk] = useState(true);
  useEffect(() => { setAsk(localStorage.getItem(NO_ASK) === null); }, []); // eslint-disable-line react-hooks/set-state-in-effect
  const remember = (on: boolean) => {
    setAsk(on);
    if (on) localStorage.removeItem(NO_ASK); else localStorage.setItem(NO_ASK, "1");
  };

  if (features && !features.includes("packs")) return <><h1>Packs</h1><p>Packs are not switched on yet.</p></>;
  if (!shop) return <div className="stack loading-page"><h1>Packs</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={4} />}</div>;

  const open = async (request: () => Promise<Opened | null>, failed?: (e: ApiError) => Promise<void>) => {
    setBusy(true);
    try {
      const got = await request();
      if (got) {
        forgetOwned();
        setOpened(got);
        const fresh = await api.shop();
        setShop({ ...fresh, coins: got.coins });
      }
      setError(null);
    } catch (e) {
      await failed?.(e as ApiError);
      setError(e as ApiError);
    }
    setBusy(false);
  };
  /** The cards of an earlier purchase nobody saw, if the server charged for it. */
  const offer = async (k: string) => {
    const found = await api.paidPack(k).catch((e: ApiError) => { if (e.status === 404) return null; throw e; });
    setUnseen(found);
    return !!found;
  };
  const buy = (p: Pack) => {
    setAsking(null);
    if (key.current?.pack !== p.pack) key.current = null;
    return open(async () => {
      const old = localStorage.getItem(PAID);
      if (old && old !== key.current?.key && await offer(old)) return null; // show that one before buying another
      key.current ??= { pack: p.pack, key: crypto.randomUUID() };
      localStorage.setItem(PAID, key.current.key);
      const got = await api.buyPack(p.pack, key.current.key);
      key.current = null; cue("buy");
      return { ...got, paid: true };
    }, async (e) => {
      // only these prove nothing was charged; after anything else the pack may be paid for
      if ([402, 404, 422, 429].includes(e.status)) { key.current = null; localStorage.removeItem(PAID); return; }
      const k = localStorage.getItem(PAID);
      if (k) await offer(k).catch(() => {});
    });
  };
  return (
    <>
      <h1 ref={title} tabIndex={-1}>Packs</h1>
      <p role="status" className="coin-chip">Coins: <b>{shop.coins}</b></p>
      <p className="muted">Earn them by finishing rounds. Cards are never for sale for real money.</p>
      {error && <ErrorPanel error={error} onRetry={() => setError(null)} />}
      {unseen && (
        <section aria-label="Paid pack" className="stack">
          <p>A pack you paid for was not shown to the end. Open it before buying another.</p>
          <div><button type="button" className="btn" onClick={() => { setOpened({ ...unseen, paid: true }); setUnseen(null); }}>Show its cards</button></div>
        </section>
      )}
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
      {opened && <Opening opened={opened} onSeen={() => { if (opened.paid) localStorage.removeItem(PAID); }} onDone={() => { setOpened(null); title.current?.focus(); }} />}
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
            <button type="button" className="btn" disabled={busy || !!unseen || shop.coins < p.price} onClick={() => (ask ? setAsking(p) : void buy(p))}>
              {shop.coins < p.price ? `Need ${p.price - shop.coins} more coins` : `Buy for ${p.price} coins`}
            </button>
            {shop.coins < p.price && <div className="stack"><p className="small">Every right answer pays coins.</p><ButtonLink href={PLAY}>Play a round to earn them</ButtonLink></div>}
          </li>
        ))}
      </ul>
      <label className="check"><input type="checkbox" checked={ask} onChange={(e) => remember(e.target.checked)} />Ask before buying a pack</label>
      {asking && (
        <dialog className="zoom stack" ref={(d) => { if (d && !d.open) d.showModal(); }} onClose={() => setAsking(null)} aria-labelledby="buy-h">
          <h2 id="buy-h">Buy a {asking.title} pack?</h2>
          <p>{asking.price} coins for {asking.size} cards. You have {shop.coins}, so {shop.coins - asking.price} will be left. {asking.guarantee}.</p>
          <div className="row">
            <button type="button" className="btn" onClick={() => void buy(asking)}>Yes, buy it</button>
            <button type="button" className="btn ghost" onClick={() => setAsking(null)}>Not now</button>
          </div>
        </dialog>
      )}
    </>
  );
}
