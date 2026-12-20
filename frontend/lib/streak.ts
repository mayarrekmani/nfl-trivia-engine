/** The anonymous streak: consecutive New York dates played, kept in this browser. Dates are
 *  "YYYY-MM-DD" from the server, so the visitor's own time zone and clock never matter. */
const KEY = "nfl-trivia-streak";

const dayNumber = (iso: string) => Date.parse(`${iso}T00:00:00Z`) / 86_400_000; // UTC: no DST

function read(): { last: string; count: number } | null {
  try { return JSON.parse(localStorage.getItem(KEY) ?? "null"); } catch { return null; }
}

/** The streak as it stands on `today`: it survives until a whole day is missed. */
export function streakOn(today: string): number {
  const s = read();
  return s && dayNumber(today) - dayNumber(s.last) <= 1 ? s.count : 0;
}

/** Marks `today` as played and returns the streak. */
export function recordDay(today: string): number {
  const count = read()?.last === today ? streakOn(today) : streakOn(today) + 1;
  try { localStorage.setItem(KEY, JSON.stringify({ last: today, count })); } catch { /* private mode */ }
  return count;
}
