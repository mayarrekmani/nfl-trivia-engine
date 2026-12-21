"use client";
import { useEffect, useState } from "react";
import Avatar, { NAMES } from "@/components/avatar/Avatar";
import XpBar from "@/components/arcade/XpBar";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import StatusMessage from "@/components/StatusMessage";
import { api, ApiError, type AvatarState, type Trophy } from "@/lib/api";
import { useArcade } from "@/lib/arcade";
import { useMeta } from "@/lib/useMeta";

const PARTS: [string, string][] = [
  ["shape", "Helmet shape"], ["helmet", "Helmet color"], ["mask", "Facemask"], ["jersey", "Jersey color"], ["eyeblack", "Eye black"], ["accessory", "Accessory"],
];

export default function Profile() {
  const { progress: p } = useArcade();
  const [data, setData] = useState<AvatarState | null>(null);
  const [look, setLook] = useState<AvatarState["avatar"] | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const load = () => api.avatar().then((d) => { setData(d); setLook(d.avatar); setError(null); }, (e: ApiError) => setError(e));
  const features = useMeta()?.features;
  const off = features && !(features.includes("arcade") && features.includes("avatar"));
  useEffect(() => { void load(); }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setNote(""); setError(null);
    try { const d = await api.saveAvatar(look!); setData(d); setNote("Saved."); window.dispatchEvent(new CustomEvent("look", { detail: d.avatar })); }
    catch (x) { setError(x as ApiError); }
  };
  const quests = features?.includes("quests");
  const [trophies, setTrophies] = useState<Trophy[]>([]);
  useEffect(() => { if (quests) api.trophies().then(setTrophies, () => {}); }, [quests]);
  if (off) return <><h1>Profile</h1><p>Profiles are not switched on yet.</p></>;
  if (!data || !look) return <><h1>Profile</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <Skeleton lines={5} />}</>;
  const nickname = String(look.nickname);

  return (
    <>
      <h1>{data.avatar.nickname || "Profile"}</h1>
      <section className="card stack" aria-label="Your mascot">
        <Avatar look={look} size={200} label="Your mascot" />
        {p && (
          <>
            <h2>Level {p.level}, {p.title}</h2>
            <XpBar p={p} />
            {p.next_unlock && <p className="small">Next new part at level {p.next_unlock}.</p>}
            <dl className="hub-stats num">
              <div><dt>Rounds</dt><dd>{p.rounds}</dd></div>
              <div><dt>Correct</dt><dd>{p.correct}</dd></div>
              <div><dt>Accuracy</dt><dd>{p.rounds ? Math.min(100, Math.round((100 * p.correct) / p.rounds)) : 0}%</dd></div>
              <div><dt>Best run</dt><dd>{p.best_streak}</dd></div>
              <div><dt>Favorite team</dt><dd>{data.favorite_team ?? "None yet"}</dd></div>
            </dl>
          </>
        )}
      </section>
      {trophies.length > 0 && (
        <section className="card stack" aria-labelledby="trophy-h">
          <h2 id="trophy-h">Trophy case: {trophies.filter((t) => t.earned).length} of {trophies.length}</h2>
          <ul className="trophies">
            {trophies.map((t, i) => (
              <li key={i} className={t.earned ? "got" : undefined}>
                <strong>{t.title}</strong>
                <span className="small">{t.text}</span>
                <span className="small">{t.earned ? "Earned" : "Locked"}{t.rarity != null && `, ${t.rarity}% of players have it`}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <form className="card stack" onSubmit={save}>
        {PARTS.map(([key, title]) => (
          <fieldset key={key}>
            <legend>{title}</legend>
            <div className="radios">
              {NAMES[key].map((name, i) => {
                const need = data.locks[key][i], open = need !== null && need <= data.level;
                return (
                  <label key={name} className={open ? undefined : "muted"}>
                    <input type="radio" name={key} disabled={!open} checked={look[key] === i} onChange={() => setLook({ ...look, [key]: i })} />
                    {name}{!open && (need === null ? " (achievement)" : ` (level ${need})`)}
                  </label>
                );
              })}
            </div>
          </fieldset>
        ))}
        <div className="field"><label htmlFor="num">Jersey number</label>
          <input id="num" type="number" min={0} max={99} required value={look.number} onChange={(e) => setLook({ ...look, number: Number(e.target.value) })} /></div>
        <div className="field"><label htmlFor="nick">Nickname</label>
          <input id="nick" type="text" maxLength={20} value={nickname} onChange={(e) => setLook({ ...look, nickname: e.target.value })} /></div>
        {error && <ErrorPanel error={error} />}
        <div><button type="submit" className="btn">Save</button></div>
        <StatusMessage tone="ok">{note}</StatusMessage>
      </form>
    </>
  );
}
