"use client";
import { useCallback, useEffect, useState } from "react";
import ErrorPanel from "@/components/ErrorPanel";
import Skeleton from "@/components/Skeleton";
import TableWrap from "@/components/TableWrap";
import { remember, signedIn } from "@/lib/account";
import { api, ApiError, type Profile } from "@/lib/api";
import { boardModes } from "@/lib/boards";
import ButtonLink from "@/components/ButtonLink";

const asError = (e: unknown) => (e instanceof ApiError ? e : new ApiError(0, "Something went wrong. Retry."));

function Secret({ id, label, value, set, fresh }: { id: string; label: string; value: string; set: (v: string) => void; fresh?: boolean }) {
  return (
    <div className="field"><label htmlFor={id}>{label}</label>
      <input id={id} type="password" required minLength={8} maxLength={128} autoComplete={fresh ? "new-password" : "current-password"}
        value={value} onChange={(e) => set(e.target.value)} />
      {fresh && <span className="small">At least 8 characters.</span>}
    </div>
  );
}

export default function Account() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [ready, setReady] = useState(false);
  const [isNew, setNew] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);

  const show = useCallback((p: Profile | null) => {
    remember(p); setProfile(p); setPassword(""); setNext(""); setConfirm(""); setNew(false);
  }, []);
  const load = useCallback(async () => {
    setError(null);
    try {
      if (signedIn()) show(await api.me());
    } catch (e) {
      const err = asError(e);
      if (err.status === 401) show(null); else setError(err);
    }
    setReady(true);
  }, [show]);
  useEffect(() => { void load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  const act = (fn: () => Promise<void>) => async (e?: React.FormEvent) => {
    e?.preventDefault();
    setBusy(true); setError(null); setNote("");
    try { await fn(); } catch (err) { setError(asError(err)); } finally { setBusy(false); }
  };
  const enter = act(async () => show(await (isNew ? api.signup : api.login)(username, password)));
  const logout = act(async () => {
    await api.logout().catch((e) => { if (asError(e).status !== 401) throw e; });
    show(null); setNote("You are logged out.");
  });
  const change = act(async () => { show(await api.changePassword(password, next)); setNote("Password changed."); });
  const remove = act(async () => { await api.deleteAccount(confirm); show(null); setNote("Your account and its data are deleted."); });

  return (
    <>
      <h1>{profile ? profile.username : isNew ? "Create an account" : "Log in"}</h1>
      <p role="status" className="status ok">{note}</p>
      {error && <ErrorPanel error={error} onRetry={ready ? undefined : load} />}
      {!ready && !error && <Skeleton lines={4} />}
      {ready && !profile && (
        <form className="card" onSubmit={enter} aria-busy={busy}>
          <p>An account puts your scores on the leaderboard and keeps your daily streak on every device. You can play without one.</p>
          <div><ButtonLink variant="quiet" href="/leaderboard">See the leaderboard</ButtonLink></div>
          <div className="field"><label htmlFor="username">Username</label>
            <input id="username" type="text" required minLength={3} maxLength={20} autoComplete="username" autoCapitalize="none" spellCheck={false}
              value={username} onChange={(e) => setUsername(e.target.value)} />
            {isNew && <span className="small">3 to 20 letters, numbers or underscores. Everyone can see it.</span>}
          </div>
          <Secret id="password" label="Password" value={password} set={setPassword} fresh={isNew} />
          {isNew && <p className="small">No email is asked for, so a forgotten password cannot be reset.</p>}
          <div className="row">
            <button type="submit" className="btn" disabled={busy}>{isNew ? "Create account" : "Log in"}</button>
            <button type="button" className="btn ghost" onClick={() => { setNew(!isNew); setError(null); }}>
              {isNew ? "I have an account" : "I need an account"}
            </button>
          </div>
        </form>
      )}
      {profile && (
        <>
          <section className="card" aria-labelledby="stats-h">
            <h2 id="stats-h">Your record</h2>
            <p>Daily streak: <strong className="num">{profile.streak}</strong> {profile.streak === 1 ? "day" : "days"}.</p>
            {profile.standings.length === 0
              ? <p className="empty">No ranked scores yet. Answer a round while logged in.</p>
              : (
                <TableWrap label="Your ranks">
                  <table>
                    <thead><tr><th scope="col">Mode</th><th scope="col">All-time rank</th><th scope="col">Points</th></tr></thead>
                    <tbody>{profile.standings.map((s) => (
                      <tr key={s.mode}><th scope="row">{boardModes[s.mode]}</th><td className="num">{s.rank}</td><td className="num">{s.score.toLocaleString("en-US")}</td></tr>
                    ))}</tbody>
                  </table>
                </TableWrap>
              )}
            <div className="row">
              <ButtonLink variant="primary" href="/leaderboard">See the leaderboard</ButtonLink>
              <button type="button" className="btn ghost" onClick={() => void logout()} disabled={busy}>Log out</button>
            </div>
          </section>
          <form className="card" onSubmit={change} aria-labelledby="pw-h">
            <h2 id="pw-h">Change password</h2>
            <Secret id="old" label="Current password" value={password} set={setPassword} />
            <Secret id="new" label="New password" value={next} set={setNext} fresh />
            <div><button type="submit" className="btn" disabled={busy}>Change password</button></div>
          </form>
          <form className="card" onSubmit={remove} aria-labelledby="del-h">
            <h2 id="del-h">Delete account</h2>
            <p>This removes your account, rounds, scores and streak. It cannot be undone.</p>
            <Secret id="confirm" label="Password, to confirm" value={confirm} set={setConfirm} />
            <div><button type="submit" className="btn ghost" disabled={busy}>Delete my account</button></div>
          </form>
        </>
      )}
    </>
  );
}
