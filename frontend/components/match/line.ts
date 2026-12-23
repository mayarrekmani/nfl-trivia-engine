import type { SeasonView } from "@/lib/api";

/** "Season 1: game 6 of 17, 5-1", for the hub and the season page. */
export function seasonLine(s: NonNullable<SeasonView["season"]>): string {
  const where = s.next.playoff ? `${s.next.round} playoff game` : `game ${s.next.game} of 17`;
  return `Season ${s.number}: ${where}, ${s.wins}-${s.losses}`;
}
