"use client";
import Photo from "@/components/Photo";
import { useEffect, useRef, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import Arena, { STATS, stars } from "@/components/battle/Arena";
import SquadBuilder from "@/components/squad/SquadBuilder";
import { api, ApiError, type Battle, type BattleView, type OwnedCard, type Ranked, type Stat } from "@/lib/api";
import { useMeta } from "@/lib/useMeta";
import ButtonLink from "@/components/ButtonLink";
import External from "@/components/External";

function Trophies({ title, rows }: { title: string; rows: Ranked[] }) {
  return (
    <section className="stack">
      <h3>{title}</h3>
      {rows.length === 0 ? <p className="muted">No trophies yet. Win an online battle to open the ladder.</p> : (
        <table className="ranks">
          <thead><tr><th scope="col">Rank</th><th scope="col">Player</th><th scope="col" className="n">Trophies</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.name} className={r.you ? "you" : undefined}><td className="num">{r.rank}</td><th scope="row">{r.name}{r.you && " (you)"}</th><td className="n num">{r.trophies}</td></tr>)}</tbody>
        </table>
      )}
    </section>
  );
}

/** Five of the player's own cards. */
function Picker({ size, chosen, busy, onSave }: { size: number; chosen: string[]; busy: boolean; onSave: (ids: string[]) => void }) {
  const [cards, setCards] = useState<OwnedCard[] | null>(null);
  const [picked, setPicked] = useState(chosen);
  const [error, setError] = useState<ApiError | null>(null);
  useEffect(() => { api.collection().then((c) => setCards([...c.cards].sort((a, b) => b.rating - a.rating)), setError); }, []);
  if (error) return <ErrorPanel error={error} />;
  if (!cards) return <Skeleton lines={3} />;
  const players = new Set(cards.filter((c) => picked.includes(c.card_id)).map((c) => c.player_id));
  return (
    <div className="stack">
      <p role="status">{picked.length} of {size} chosen.</p>
      <ul className="picker">
        {cards.map((c) => {
          const on = picked.includes(c.card_id);
          return (
            <li key={c.card_id}>
              <label>
                <input type="checkbox" checked={on} disabled={!on && (picked.length >= size || players.has(c.player_id))}
                  onChange={() => setPicked(on ? picked.filter((i) => i !== c.card_id) : [...picked, c.card_id])} />
                <span><b>{c.display_name}</b> {c.position} {c.rating}
                  <small className="num">{c.stats ? Object.entries(STATS).map(([k, [short]]) => `${short} ${c.stats![k as keyof typeof STATS]}`).join("  ") : c.series}</small></span>
              </label>
            </li>
          );
        })}
      </ul>
      <div><button type="button" className="btn" disabled={busy || picked.length !== size} onClick={() => onSave(picked)}>Save these five</button></div>
    </div>
  );
}

export default function Battles() {
  const features = useMeta()?.features;
  const [view, setView] = useState<BattleView | null>(null);
  const [fight, setFight] = useState(false); // on the battle screen rather than the lobby
  const [picking, setPicking] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const working = useRef(false);
  const acted = useRef(0);

  /** One request at a time; a failed one shows its reason and changes nothing. */
  const act = async (fn: () => Promise<BattleView>) => {
    if (working.current) return null;
    working.current = true; acted.current += 1; setBusy(true); setError(null);
    try { const v = await fn(); setView(v); return v; }
    catch (e) { setError(e as ApiError); return null; }
    finally { working.current = false; setBusy(false); }
  };
  /** Read again after a squad change; an answer that a later action overtook is dropped. */
  const reread = () => {
    const at = acted.current;
    void api.battles().then((v) => { if (at === acted.current) setView(v); }, setError);
  };
  useEffect(() => { void api.battles().then((v) => { setView(v); setFight(!!v.battle && !v.battle.done); }, setError); }, []);

  if (features && !features.includes("battles")) return <><h1>Card battles</h1><p>Card battles are not switched on yet.</p></>;
  if (!view) return <div className="stack loading-page"><h1>Card battles</h1>{error ? <ErrorPanel error={error} onRetry={() => location.reload()} /> : <Skeleton lines={5} />}</div>;
  // the new site can be live a few minutes before the new server
  if (!Array.isArray(view.hand)) return <><h1>Card battles</h1><p>Card battles are being updated. Try again in a few minutes.</p></>;

  const enter = (fn: () => Promise<BattleView>) => void act(fn).then((v) => { if (v) setFight(true); });
  const again = (stage: number | null) => enter(() => (stage ? api.battleStart(stage) : api.battleMatch()));
  const open = view.battle && !view.battle.done ? view.battle : null;
  const ready = view.hand.length === view.size;
  const lock = async (card: string, stat: Stat) => {
    const b = view.battle as Battle;
    const v = await act(() => api.battleLock(b.id, b.rounds.length, card, stat));
    // refused: the battle may have timed out or moved on elsewhere, so show how it really stands
    if (!v) await api.battles().then(setView, () => {});
    return v?.battle ?? null;
  };

  if (fight && view.battle) {
    const id = view.battle.id;
    return (
      <>
        {error && <ErrorPanel error={error} />}
        <Arena key={id} battle={view.battle} stages={view.stages} busy={busy} onLock={lock} onAgain={again}
          onForfeit={() => void act(() => api.battleForfeit(id))} onBack={() => { setFight(false); window.scrollTo(0, 0); }} />
      </>
    );
  }

  const online = view.online;
  return (
    <div className="stack">
      <h1>Card battles</h1>
      {error && <ErrorPanel error={error} />}
      <p>Five cards each, five rounds. Each round you call one of two stats, you both lock a card in secret, and the higher number takes the round. Each stat is played once. Level numbers go to the higher overall rating.</p>

      {open && (
        <div className="card row">
          <p><strong>A battle is waiting:</strong> {open.name}, you {open.score[0]}, them {open.score[1]}.</p>
          <button type="button" className="btn" data-next onClick={() => setFight(true)}>Resume battle</button>
        </div>
      )}

      <div className="modes">
        <section className="mode">
          <h2>Campaign</h2>
          <p>Stage {view.next} of {view.stages}{view.bosses[view.next] ? `, boss: ${view.bosses[view.next]}` : ""}.</p>
          <button type="button" className="btn" data-next={open ? undefined : true} disabled={busy || !ready || !!open} onClick={() => again(view.next)}>Fight stage {view.next}</button>
          {!ready && <p className="small">Needs {view.size} cards. Open packs below.</p>}
        </section>
        <section className="mode">
          <h2>{online ? "Online" : "Practice"}</h2>
          <p>{!online ? "A computer squad about as strong as yours."
            : online.signed_in ? `Another player's saved five. You have ${online.trophies} ${online.trophies === 1 ? "trophy" : "trophies"}.`
              : "Sign in to meet other players and win trophies. Until then you face a practice opponent."}</p>
          <button type="button" className="btn" disabled={busy || !ready || !!open} onClick={() => again(null)}>{online?.signed_in ? "Find an opponent" : "Play a practice match"}</button>
          {online && !online.signed_in && <div style={{ marginTop: "var(--s-2)" }}><ButtonLink href="/account">Sign in</ButtonLink></div>}
        </section>
      </div>

      <SquadBuilder onChange={reread} emptyNote={ready ? ". You can still battle: your best other cards fill the hand." : `. Open packs until you own ${view.size} cards to battle.`} />

      <section className="stack" aria-label="Your five">
        <h2>Choose your hand</h2>
        {ready && <p>Your best five, squad cards first. Swap any of them; the numbers include position bonuses.</p>}
        {!ready && <div className="row"><p><strong>You need {view.size} cards to battle.</strong></p><ButtonLink href="/packs">Open packs</ButtonLink></div>}
        <ul className="five">
          {view.hand.map((c) => (
            <li key={c.card_id}>
              <Photo url={c.picture} loading="lazy" fallback={<span className="blank" aria-hidden="true" />} />
              <b>{c.name}</b> <span className="num">{c.position} {c.rating}</span>
              <dl className="five-stats num">{Object.entries(STATS).map(([k, [short, long]]) => <div key={k}><dt><abbr title={long}>{short}</abbr></dt><dd>{c.values[k as Stat]}</dd></div>)}</dl>
              {c.credit && c.credit_url && <span className="small"><External href={c.credit_url}>{c.credit}</External></span>}
            </li>
          ))}
        </ul>
        {ready && <div className="row">
          <button type="button" className="btn ghost" aria-expanded={picking} onClick={() => setPicking(!picking)}>{picking ? "Keep these" : "Change your five"}</button>
          <button type="button" className="btn ghost" disabled={busy} onClick={() => void act(() => api.battleHand([])).then((v) => { if (v) setPicking(false); })}>Pick my best five</button>
          <ButtonLink href="/collection">Collection</ButtonLink>
        </div>}
        {picking && <Picker key={view.hand.map((c) => c.card_id).join()} size={view.size} chosen={view.hand.map((c) => c.card_id)} busy={busy}
          onSave={(ids) => void act(() => api.battleHand(ids)).then((v) => { if (v) setPicking(false); })} />}
      </section>

      {/* battles from before the list was kept: only the online ones are stored */}
      {!view.history?.length && !!online?.recent?.length && (
        <details className="help">
          <summary>Your last {online.recent.length} online {online.recent.length === 1 ? "battle" : "battles"}</summary>
          <ul className="answers">{online.recent.map((r, i) => <li key={i}><span>{r.day}: {r.name}</span> <span className="end">{r.result === "won" ? "Won" : r.result === "lost" ? "Lost" : "Draw"}, +{r.trophies}</span></li>)}</ul>
        </details>
      )}
      {!!view.history?.length && (
        <details className="help">
          <summary>Recent battles ({view.history.length})</summary>
          <ul className="answers">{view.history.map((r) => (
            <li key={r.at}>
              <span>{r.day}: {r.kind === "campaign" ? `Stage ${r.stage}, ` : ""}{r.name}.{r.card && r.stat ? ` Best: ${r.card}, ${STATS[r.stat][1]}.` : ""}</span>{" "}
              <span className="end">{r.result === "won" ? "Won" : r.result === "lost" ? "Lost" : "Draw"} {r.score[0]}-{r.score[1]}
                {[[r.coins, "coins"], [r.xp, "XP"], [r.trophies ?? 0, "trophies"]].filter(([n]) => n).map(([n, unit]) => `, +${n} ${unit}`).join("")}</span>
            </li>
          ))}</ul>
        </details>
      )}
      <section className="stack" aria-label="Campaign stages">
        <h2>Campaign stages</h2>
        <ol className="ladder">
          {Array.from({ length: view.stages }, (_, i) => i + 1).map((n) => {
            const got = view.cleared[n] ?? 0, unlocked = n <= view.next, boss = view.bosses[n];
            return (
              <li key={n}>
                <button type="button" className={`square${got ? " done" : ""}`} disabled={!unlocked || busy || !ready || !!open} onClick={() => again(n)}>
                  <b><span className="sr-only">Stage </span>{n}</b>{" "}
                  {boss && <span>Boss<span className="sr-only">: {boss}</span></span>}{" "}
                  {got
                    ? <span><span aria-hidden="true">{stars(got)}</span><span className="sr-only">{got} of 3 stars</span></span>
                    : <span>{unlocked ? "Open" : "Locked"}</span>}
                </button>
              </li>
            );
          })}
        </ol>
      </section>

      {online && (
        <section className="stack" aria-label="Trophy ladder">
          <h2>Trophy ladder</h2>
          <div className="modes"><Trophies title="This week" rows={online.week} /><Trophies title="All time" rows={online.all} /></div>
        </section>
      )}
      <p className="small muted">
        Battle rewards left today: {view.caps.training.left} of {view.caps.training.cap} training points.
        Coins have no limit; training points above what is left are not paid later.
      </p>
    </div>
  );
}
