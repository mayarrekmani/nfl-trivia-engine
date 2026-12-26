// Shared by every mode's e2e tests. Selectors are accessible roles and names.
// Right answers are computed from the league the e2e API seeded (dumped from its database), never from the API.
import { readFileSync } from "node:fs";
import { expect, test as base, type Locator, type Page, type Response } from "@playwright/test";
import { API, dumpPath } from "./env";

interface PlayerRow {
  player_id: string;
  display_name: string;
  position_group: string;
  active: boolean;
  headshot_url: string | null;
  first_season: number;
  last_season: number;
}
interface StatRow {
  player_id: string;
  season: number;
  season_type: string;
  [col: string]: string | number;
}
interface League {
  players: PlayerRow[];
  history: { player_id: string; team_id: string; season: number; season_type: string }[];
  stats: Map<string, StatRow[]>;
  nameCount: Map<string, number>;
}

const SUFFIXES = ["jr", "sr", "ii", "iii", "iv"];
/** Lower case, no accents or punctuation; a trailing suffix is kept, as in the stored aliases. */
export function norm(name: string): string {
  const t = name
    .normalize("NFKD")
    .replace(/[^\x00-\x7f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9 ]/g, "")
    .split(/\s+/)
    .filter(Boolean);
  return t.join(" ");
}
/** The same without the suffix: the second alias every suffixed player has. */
export function stripSuffix(name: string): string {
  const t = norm(name).split(" ");
  return t.length > 2 && SUFFIXES.includes(t[t.length - 1]) ? t.slice(0, -1).join(" ") : t.join(" ");
}

let cached: League | undefined;
export function league(): League {
  if (cached) return cached;
  const raw = JSON.parse(readFileSync(dumpPath, "utf8")) as Omit<League, "stats" | "nameCount"> & { stats: StatRow[] };
  const stats = new Map<string, StatRow[]>();
  for (const s of raw.stats) stats.set(s.player_id, [...(stats.get(s.player_id) ?? []), s]);
  const nameCount = new Map<string, number>();
  for (const p of raw.players)
    for (const k of new Set([norm(p.display_name), stripSuffix(p.display_name)])) nameCount.set(k, (nameCount.get(k) ?? 0) + 1);
  return (cached = { players: raw.players, history: raw.history, stats, nameCount });
}

/** True when no other player has this name as an alias, so typing it is unambiguous. */
export const isUnique = (name: string): boolean => league().nameCount.get(norm(name)) === 1;

const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
  "base64",
);

export interface Body {
  url: string;
  method: string;
  body: string;
}
export interface Net {
  /** While true every API call fails like an unreachable server. */
  down: boolean;
  /** Headshot host answers 404 (a broken image) while true. */
  brokenImages: boolean;
  /** Console errors and uncaught page errors (failed resource loads excluded: tests cause those on purpose). */
  errors: string[];
  /** Raw API response bodies, in order; await it so bodies still being read are included. */
  bodies: () => Promise<Body[]>;
}

/** Serves the image host locally, can simulate an unreachable API or a broken image, records bodies and errors. */
export async function wireNetwork(page: Page): Promise<Net> {
  const pending: Promise<Body>[] = [];
  const net: Net = { down: false, brokenImages: false, errors: [], bodies: async () => Promise.all(pending) };
  await page.route("https://img.example.test/**", (r) =>
    net.brokenImages ? r.fulfill({ status: 404, body: "" }) : r.fulfill({ contentType: "image/png", body: PNG }),
  );
  await page.route(`${API}/**`, (route) => (net.down ? route.abort("connectionrefused") : route.fallback()));
  page.on("response", (r) => {
    if (!r.url().startsWith(API)) return;
    const meta = { url: r.url(), method: r.request().method() };
    pending.push(r.text().then((body) => ({ ...meta, body }), () => ({ ...meta, body: "" })));
  });
  page.on("console", (m) => {
    if (m.type() === "error" && !m.text().startsWith("Failed to load resource")) net.errors.push(m.text());
  });
  page.on("pageerror", (e) => net.errors.push(String(e)));
  return net;
}

/** Waits until some recorded API response contains the text (the reveal arrives a moment after the screen changes). */
export async function expectSeen(net: Net, text: string): Promise<void> {
  await expect.poll(async () => (await net.bodies()).some((b) => b.body.includes(text)), { timeout: 10_000 }).toBe(true);
}

export const test = base.extend<{ net: Net; level: string | null; collectGifts: boolean }>({
  // the level-up screen is modal; specs that are not about it close it as a player would
  collectGifts: [true, { option: true }],
  // Older specs type answers, which is how Medium plays; the saved level is Easy (multiple choice) unless a spec sets `level: null`.
  level: ["medium", { option: true }],
  net: [
    async ({ page, level, collectGifts }, provide) => {
      const net = await wireNetwork(page);
      if (collectGifts) await page.addLocatorHandler(page.locator("dialog.gift[open]"), (d) => d.getByRole("button", { name: "Collect" }).click());
      if (level) {
        await page.route(/\/progress$/, async (route) => {
          if (route.request().method() !== "GET") return route.fallback();
          try {
            const res = await route.fetch();
            await route.fulfill({ response: res, json: { ...(await res.json()), difficulty: level } });
          } catch { /* the page closed mid-request */ }
        });
      }
      await provide(net);
      expect(net.errors, "no console errors in the production build").toEqual([]);
    },
    { auto: true }, // every test gets the wiring, whether or not it asks for `net`
  ],
});
export { expect };

export interface Target {
  player_id: string;
  display_name: string;
  active: boolean;
  headshot_url: string;
}

export function playerByHeadshot(url: string): Target {
  const p = league().players.find((x) => x.headshot_url === url);
  if (!p) throw new Error(`no seeded player has headshot ${url}`);
  return p as Target;
}

/** A unique name from another family than `not`, for wrong answers; `skip` picks the next one. */
export function otherName(not: string, skip = 0, group = "WR"): string {
  const L = league();
  const family = (n: string) => n.split(" ")[1];
  const me = L.players.find((p) => p.player_id === not)!;
  return L.players
    .filter(
      (p) =>
        p.position_group === group &&
        p.player_id !== not &&
        family(p.display_name) !== family(me.display_name) &&
        isUnique(p.display_name),
    )
    .map((p) => p.display_name)[skip];
}

export interface Setup {
  difficulty?: "Easy" | "Medium" | "Hard" | "Expert" | "Random";
  players?: "Active and retired" | "Active only" | "Retired only";
  round?: "One answer" | "Unlimited answers" | "Timed";
  limit?: number;
}

export async function startWho(page: Page, s: Setup = { difficulty: "Medium" }): Promise<Target> {
  await page.goto("/who");
  await page.waitForLoadState("networkidle"); // WebKit can lose a choice made before the page is live
  return startRound(page, s);
}

/** Fills the setup form, starts the round and resolves the seeded target of the challenge it gets. */
export async function startRound(page: Page, s: Setup): Promise<Target> {
  if (s.difficulty) await page.getByLabel("Difficulty").selectOption({ label: s.difficulty });
  if (s.players) await page.getByLabel("Players").selectOption({ label: s.players });
  if (s.round) await page.getByRole("radio", { name: s.round }).check();
  if (s.limit) await page.getByLabel("Time limit in seconds").fill(String(s.limit));
  const generated = page.waitForResponse((r) => r.url().endsWith("/game/generate") && r.request().method() === "POST" && r.status() !== 204); // 204 is the round prepared ahead
  await page.getByRole("button", { name: "Start round" }).click();
  return targetOf(await generated);
}

export async function targetOf(res: Response): Promise<Target> {
  const { headshot_url } = (await res.json()) as { headshot_url: string };
  return playerByHeadshot(headshot_url);
}

/** A new player owns nothing until the free Starter pack is opened. */
export async function openStarter(page: Page): Promise<void> {
  await page.goto("/packs");
  await page.getByRole("button", { name: "Open your Starter pack" }).click();
  await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
  const skip = page.getByRole("button", { name: "Skip" }); // reduced motion has none: every card is already up
  await expect(skip.or(page.getByRole("button", { name: "Done" }))).not.toHaveCount(0);
  if (await skip.isVisible()) await skip.click();
}

/** Opens the Collection and zooms in on one of the owned cards. */
export async function openCard(page: Page, n = 0): Promise<void> {
  await page.goto("/collection");
  await page.getByLabel("Show only owned").check();
  await page.locator(".sticker").nth(n).click();
  await page.locator("dialog.zoom .ucard").waitFor();
}

export const answerBox = (page: Page): Locator => page.getByRole("combobox", { name: "Your answer" });
export const scoreboard = (page: Page): Locator => page.getByRole("region", { name: "Scoreboard" });
export const roundOver = (page: Page): Locator => page.getByRole("heading", { name: "Round over" });

/** Types an answer and submits it; fails when the game ignores the click. */
export async function answer(page: Page, text: string): Promise<void> {
  await answerBox(page).fill(text);
  const sent = page.waitForRequest((r) => r.url().endsWith("/game/validate"), { timeout: 5000 });
  await page.getByRole("button", { name: "Submit answer" }).click();
  await sent;
}

/** Types a name and returns the suggestion of that exact player; namesakes can look the same, so it goes by ID. */
export async function suggestion(page: Page, name: string, playerId: string): Promise<Locator> {
  const found = page.waitForResponse((r) => r.url().includes("/players/search"));
  await answerBox(page).fill(name);
  const hits = (await (await found).json()) as { player_id: string }[];
  const i = hits.findIndex((h) => h.player_id === playerId);
  expect(i, `${name} is suggested`).toBeGreaterThanOrEqual(0);
  await expect(page.getByRole("option")).toHaveCount(hits.length);
  return page.getByRole("option").nth(i);
}

/** Submits with Enter from the answer box; fails when the game ignores the key. */
export async function submitWithEnter(page: Page): Promise<void> {
  const sent = page.waitForRequest((r) => r.url().endsWith("/game/validate"), { timeout: 5000 });
  await page.keyboard.press("Enter");
  await sent;
}

/** Next round from the reveal; resolves the response of whichever call starts it (/game/next or /game/generate). */
export async function nextRoundResponse(page: Page): Promise<Response> {
  const next = page.waitForResponse(
    (r) => r.request().method() === "POST" && /\/game\/(next|generate)$/.test(r.url()) && r.status() === 201, // 204 is the round prepared ahead
  );
  await page.getByRole("button", { name: "Next round" }).click();
  return next;
}

/** Starts the next round from the reveal and resolves its target. */
export async function nextRound(page: Page): Promise<Target> {
  return targetOf(await nextRoundResponse(page));
}

export async function noHorizontalOverflow(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
}

// ---- Stat modes (Statistical Roulette) ----

export interface StatChallenge {
  challenge_id: string;
  stat_category: string;
  scope: "career" | "season";
  season: number | null;
  threshold: number;
  team: { team_id: string; name: string } | null;
  position: string | null;
  season_range: [number, number];
  include_postseason: boolean;
  eligible_count: number;
  reference_player: { name: string; value: number; player_id?: string } | null;
  round_type: string;
  difficulty: string;
  prompt: string;
}

export interface Candidate {
  player_id: string;
  display_name: string;
  val: number;
  uniq: boolean;
  played: boolean;
}

export function groupsFor(cat: string): string[] {
  if (cat.startsWith("passing")) return ["QB"];
  if (cat.startsWith("rushing")) return ["QB", "RB", "WR"];
  if (cat.startsWith("receiv") || cat === "receptions") return ["RB", "WR", "TE"];
  if (cat === "def_sacks") return ["DL", "LB"];
  if (cat === "def_tackles" || cat === "def_fumbles_forced") return ["DL", "LB", "DB"];
  return ["DB", "LB"];
}

/** Every compatible player's value in the challenge's scope and whether he played for its team. */
export function candidates(ch: StatChallenge): Candidate[] {
  const L = league();
  const [lo, hi] = ch.season_range;
  const types = ch.include_postseason ? ["REG", "POST"] : ["REG"];
  const groups = ch.position ? [ch.position] : groupsFor(ch.stat_category);
  const ref = ch.reference_player;
  const out: Candidate[] = [];
  for (const p of L.players) {
    if (!groups.includes(p.position_group)) continue;
    const rows = (L.stats.get(p.player_id) ?? []).filter(
      (s) =>
        s.season >= lo &&
        s.season <= hi &&
        types.includes(s.season_type) &&
        (ch.scope !== "season" || s.season === ch.season),
    );
    if (!rows.length) continue;
    const val = rows.reduce((a, s) => a + Number(s[ch.stat_category]), 0);
    // the reference player is excluded, identified by id (a namesake with the same value is not)
    if (ref && (ref.player_id ? p.player_id === ref.player_id : p.display_name === ref.name && val === ref.value)) continue;
    const played =
      !ch.team ||
      L.history.some(
        (h) =>
          h.player_id === p.player_id &&
          h.team_id === ch.team!.team_id &&
          (ch.scope === "season" ? h.season === ch.season : h.season >= lo && h.season <= hi) && // R313
          types.includes(h.season_type),
      );
    out.push({ player_id: p.player_id, display_name: p.display_name, val, uniq: isUnique(p.display_name), played });
  }
  return out.sort((a, b) => b.val - a.val || a.player_id.localeCompare(b.player_id));
}

export const eligibleOf = (ch: StatChallenge, c = candidates(ch)): Candidate[] =>
  c.filter((x) => x.val >= ch.threshold && x.val > 0 && x.played && x.player_id !== ch.reference_player?.player_id); // the rules exclude the reference

export interface StatSetup extends Setup {
  postseason?: boolean;
  team?: boolean;
  from?: number;
  to?: number;
}

/** Fills the setup form, starts a round and returns the challenge the server made. */
export async function startStat(
  page: Page,
  path: string,
  s: StatSetup = { difficulty: "Easy" },
  button = "Start round",
): Promise<StatChallenge> {
  await page.goto(path);
  return startStatRound(page, s, button);
}

/** Waits for the season lists, which come from /meta; a round started before they load would send made-up seasons. */
export async function metaLoaded(page: Page): Promise<void> {
  const from = page.getByLabel("From season");
  if (await from.count()) await expect(from.locator("option")).not.toHaveCount(1);
  const d = page.getByLabel("Difficulty");
  if (await d.count()) await expect(d).not.toHaveValue("easy"); // the saved level arrives after /meta; the fixture saves Medium
}

export async function startStatRound(page: Page, s: StatSetup, button = "Start round"): Promise<StatChallenge> {
  await metaLoaded(page);
  if (s.difficulty) await page.getByLabel("Difficulty").selectOption({ label: s.difficulty });
  if (s.round) await page.getByRole("radio", { name: s.round }).check();
  if (s.limit) await page.getByLabel("Time limit in seconds").fill(String(s.limit));
  if (s.from) await page.getByLabel("From season").selectOption(String(s.from));
  if (s.to) await page.getByLabel("To season").selectOption(String(s.to));
  if (s.postseason !== undefined) await page.getByRole("checkbox", { name: "Include postseason" }).setChecked(s.postseason);
  if (s.team !== undefined) await page.getByRole("checkbox", { name: "Add a team constraint" }).setChecked(s.team);
  const generated = page.waitForResponse((r) => r.url().endsWith("/game/generate") && r.request().method() === "POST" && r.status() !== 204); // 204 is the round prepared ahead
  await page.getByRole("button", { name: button }).click();
  return (await (await generated).json()) as StatChallenge;
}

export const endRound = (page: Page): Locator => page.getByRole("button", { name: /End round|Give up/ });

/** Ends the open round, then asks for the next challenge until `ok` holds. */
export async function nextStatUntil(
  page: Page,
  first: StatChallenge,
  ok: (ch: StatChallenge) => boolean,
  tries = 25,
): Promise<StatChallenge> {
  let ch = first;
  for (let i = 0; i < tries && !ok(ch); i++) {
    await endRound(page).click();
    await expect(roundOver(page)).toBeVisible();
    ch = (await (await nextRoundResponse(page)).json()) as StatChallenge;
    await expect(answerBox(page)).toBeVisible();
  }
  if (!ok(ch)) throw new Error("no suitable challenge after several rounds");
  return ch;
}

/** A name the challenge accepts: a unique one when there is one, otherwise a shared name (the server tries every namesake). */
export function acceptedName(ch: StatChallenge): string {
  const all = eligibleOf(ch);
  if (!all.length) throw new Error(`a challenge without any answer: ${JSON.stringify(ch)}`); // R21: must never happen
  return (all.find((c) => c.uniq) ?? all[0]).display_name;
}

/** Three players who do not fit, from the whole league: one position and season may hold fewer. */
export function misses(ch: StatChallenge): PlayerRow[] {
  const fits = new Set(eligibleOf(ch).map((c) => c.player_id));
  const ref = ch.reference_player;
  return league()
    .players.filter((p) => isUnique(p.display_name) && !fits.has(p.player_id) && p.player_id !== ref?.player_id && p.display_name !== ref?.name)
    .slice(0, 3);
}
