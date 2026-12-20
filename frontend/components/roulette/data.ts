import { useEffect, useState } from "react";
import { api, type Category } from "@/lib/api";

let cats: Promise<Category[]> | undefined;
let teams: Promise<{ id: string; label: string; name: string }[]> | undefined;
/** Wheel faces are public reference data (all teams, all categories), cached per page load. A failed fetch is retried next time. */
export const loadCategories = () => (cats ??= api.categories().catch((e) => { cats = undefined; throw e; }));
export const loadTeams = () => (teams ??= api.teams().then((t) => t.map((x) => ({ id: x.team_id, label: x.team_id, name: x.name }))).catch((e) => { teams = undefined; throw e; }));

export function useCategories() {
  const [c, setC] = useState<Category[]>([]);
  useEffect(() => { loadCategories().then(setC, () => {}); }, []);
  return c;
}
