/** Who is signed in, as far as this browser knows. The cookie that proves it is httpOnly; this
 *  holds only the name and the token that shows a request came from our own page. */
export interface Me { username: string; csrf: string }
const KEY = "nfl-trivia-account";

export function signedIn(): Me | null {
  if (typeof window === "undefined") return null;
  try { return JSON.parse(localStorage.getItem(KEY) ?? "null"); } catch { return null; }
}

/** A change of player starts fresh game sessions, so one person's rounds never count for another. */
export function remember(me: Me | null) {
  if (signedIn()?.username !== me?.username) {
    sessionStorage.clear();
    localStorage.removeItem("nfl-trivia-daily");
    localStorage.removeItem("nfl-trivia-daily-grid");
  }
  if (me) localStorage.setItem(KEY, JSON.stringify({ username: me.username, csrf: me.csrf }));
  else localStorage.removeItem(KEY);
  window.dispatchEvent(new Event("account")); // the HUD reloads the other player's progress
}
