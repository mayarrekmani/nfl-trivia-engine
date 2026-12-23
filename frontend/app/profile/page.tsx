"use client";
import { useEffect, useState } from "react";
import DifficultyPicker from "@/components/DifficultyPicker";
import Trophies from "@/components/match/Trophies";
import Avatar, { NAMES } from "@/components/avatar/Avatar";
import XpBar from "@/components/arcade/XpBar";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import StatusMessage from "@/components/StatusMessage";
import { api, ApiError, type AvatarState, type SeasonView, type Team, type Trophy } from "@/lib/api";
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
  const [teams, setTeams] = useState<Team[]>([]);
  useEffect(() => { api.teams().then((t) => setTeams([...t].sort((a, b) => a.name.localeCompare(b.name))), () => {}); }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setNote(""); setError(null);
    try { const d = await api.saveAvatar(look!); setData(d); setLook(d.avatar); setNote("Saved."); window.dispatchEvent(new CustomEvent("look", { detail: d.avatar })); }
    catch (x) { setError(x as ApiError); }
  };
  const quests = features?.includes("quests");
  const [trophies, setTrophies] = useState<Trophy[]>([]);
  useEffect(() => { if (quests) api.trophies().then(setTrophies, () => {}); }, [quests]);
  const [seasons, setSeasons] = useState<SeasonView["history"]>([]);
  const season = features?.includes("season");
  useEffect(() => { if (season) api.season().then((v) => setSeasons(v.history), () => {}); }, [season]);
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
              <div><dt>Favorite team</dt><dd>{data.favorite_team ?? "None"}</dd></div>
              <div><dt>Jersey number</dt><dd>#{data.avatar.number}</dd></div>
            </dl>
          </>
        )}
      </section>
      <Trophies history={seasons} />
      <section className="card"><DifficultyPicker /></section>
      <form className="card stack" onSubmit={save}>
        <h2 id="edit">Edit profile</h2>
        <div className="field"><label htmlFor="team">Favorite team</label>
          <select id="team" value={String(look.team)} onChange={(e) => setLook({ ...look, team: e.target.value })}>
            <option value="">None</option>
            {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.name}</option>)}
          </select></div>
        <div className="field"><label htmlFor="num">Jersey number</label>
          <input id="num" type="text" inputMode="numeric" autoComplete="off" maxLength={2} required pattern="00|[1-9]?[0-9]" title="00, or 0 to 99" value={String(look.number)} onChange={(e) => setLook({ ...look, number: e.target.value })} /></div>
        {PARTS.map(([key, title]) => (
          <fieldset key={key}>
            <legend>{title}</legend>
            <div className="radios">
              {key === "jersey" && (
                <label><input type="radio" name={key} checked={look[key] === -1} onChange={() => setLook({ ...look, [key]: -1 })} />Team color</label>
              )}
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
        <div className="field"><label htmlFor="nick">Nickname</label>
          <input id="nick" type="text" maxLength={20} value={nickname} onChange={(e) => setLook({ ...look, nickname: e.target.value })} /></div>
        {error && <ErrorPanel error={error} />}
        <div><button type="submit" className="btn">Save</button></div>
        <StatusMessage tone="ok">{note}</StatusMessage>
      </form>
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
    </>
  );
}
