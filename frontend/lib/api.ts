// Typed client for the game API. Field names match docs/api.md.
import type { Look } from "@/components/avatar/Avatar";
import { signedIn, type Me } from "./account";
import { friendly } from "./errors";
import { cue, type Cue } from "./sound";
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// The free server sleeps: one cheap, cookie-free request wakes it and says when it answers (R1111, R1113).
export const WAKE_LIMIT_MS = 90_000;
let waking: Promise<boolean> | null = null;
let awake = false;

async function ping(): Promise<boolean> {
  const end = Date.now() + WAKE_LIMIT_MS;
  for (let pause = 1000; ; pause = Math.min(pause * 2, 8000)) {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), Math.min(30_000, end - Date.now()));
    try {
      if ((await fetch(`${API_URL}/health`, { cache: "no-store", credentials: "omit", signal: stop.signal })).ok) return (awake = true);
    } catch { /* still asleep */ } finally { clearTimeout(timer); }
    if (Date.now() + pause >= end) return false;
    await new Promise((go) => setTimeout(go, pause));
  }
}
/** Starts once per page load; `again` asks a new round after a failed one. */
export const wake = (again = false): Promise<boolean> => (waking = (!again && waking) || ping());

export type Mode = "player_identification" | "statistical_roulette" | "random_generator" | "career_detective" | "dream_team" | "grid" | "daily" | "endless" | "grid_cell" | "connections" | "milestone";
export type Difficulty = "easy" | "medium" | "hard" | "expert" | "random";
export type Level = "easy" | "medium" | "hard" | "expert";
export type RoundType = "single" | "unlimited" | "timed";
export type Result = "correct" | "incorrect" | "duplicate" | "unknown_player" | "expired";

export interface Settings {
  mode: Mode;
  difficulty: Difficulty;
  round_type: RoundType;
  time_limit_seconds: number;
  include_postseason: boolean;
  season_range: [number, number];
  randomize_team: boolean;
  player_status: "any" | "active" | "retired";
}
export interface Stats { score: number; streak: number; best_streak: number; correct: number; attempts: number }
export interface Team { team_id: string; name: string; nickname?: string | null; color?: string | null; color2?: string | null; logo_url?: string | null }
export interface Session { session_id: string; settings: Settings; stats: Stats }
export interface HistoryRound {
  challenge_id: string; mode: Mode; prompt: string; difficulty: Difficulty; created_at: string;
  status: "open" | "finished"; points: number; answers: { submitted: string; result: Result; points: number }[];
}
export interface SessionDetail extends Session { history: HistoryRound[] }
export interface Challenge {
  challenge_id: string; session_id: string; mode: Mode; prompt: string; rules_text: string; difficulty: Difficulty;
  round_type: RoundType; created_at: string; starts_at: string; ends_at: string | null; server_now: string;
  attempts_left: number | null; surprise?: "double" | "lightning" | null; stat_category: string | null; scope: "career" | "season" | null; season: number | null;
  threshold: number | null; team: Team | null; position: string | null;
  reference_player: { player_id?: string; name: string; value: number } | null;
  eligible_count: number | null; season_range: [number, number] | null; season_cutoff: number | null;
  clues?: Clue[] | null; choices?: string[] | null;
  players?: { name: string; headshot_url: string | null }[] | null; options?: string[] | null;
  include_postseason: boolean | null; provenance: Record<string, unknown> | null; headshot_url: string | null;
}
export interface Clue { kind: string; title: string; lines: string[]; image: string | null }
export type SlotName = "QB" | "WR1" | "WR2" | "RB1" | "RB2" | "FLEX" | "TE" | "DEF";
export interface Pick { player_id: string; name: string; position: string | null; picture?: string | null; credit?: string | null; credit_url?: string | null; card_id?: string | null }
export interface Lineup {
  challenge_id: string; session_id: string; constraint: { type: string; value: string; label: string; cutoff: number };
  slots: { slot: SlotName; positions: string[] }[]; picks: Partial<Record<SlotName, Pick>>; ends_at: string | null; server_now: string;
}
export interface LineupRow { slot: SlotName; name: string | null; value: number; share: number | null }
export interface Wedge { tag: string; group: string; label: string; full: string }
export interface Spin {
  challenge_id: string; session_id: string; pack: string; daily: boolean; constraint: Lineup["constraint"] | null;
  wheel: { wedges: Wedge[]; landed: number } | null;
  slots: Lineup["slots"]; picks: Lineup["picks"]; respins: number;
  double: boolean; slot: SlotName | null; slot_wheel: { wedges: Wedge[]; landed: number } | null;
}
export interface SpinPick extends Spin { ok: boolean; reason: string | null; value: number | null; share: number | null }
export interface LineupResult { grade: string | null; percent: number; points: number; lineup: LineupRow[]; optimal: LineupRow[] }
export interface Run {
  session_id: string; challenge?: Challenge | null; step: number; lives: number; score: number; correct: number;
  streak: number; best_streak: number; multiplier: number;
  summary?: { answered: number; accuracy: number; xp: number; coins: number; missed: { number: number; prompt: string; answer: string }[] } | null;
}
export interface GridCell { row: number; col: number; player_id: string | null; name: string | null; points: number; eligible: number | null; examples: string[] | null; picture?: string | null; credit?: string | null; credit_url?: string | null }
export interface GridLabel { kind: string; label: string; value: string; color?: string | null; color2?: string | null }
export interface Grid {
  challenge_id: string; session_id: string; rows: GridLabel[]; cols: GridLabel[];
  cutoff: number; cells: GridCell[]; guesses_left: number; over: boolean; stats: Stats;
}
export interface DailyRun { session_id: string; step: number; lives: number; score: number; correct: number; marks: boolean[]; over: boolean; counts: boolean; challenge: Challenge | null }
export interface DailyState { date: string; seconds_to_next: number; run: DailyRun | null; stats: Stats | null; streak: number | null; prizes: { id: string; day: string; rank: number }[] }
export interface Profile extends Me { streak: number; standings: { mode: string; rank: number; score: number }[] }
export interface BoardRow { rank: number; username: string; score: number; avatar?: Look | null }
export interface Board { entries: BoardRow[]; you: BoardRow | null; around?: Board['entries'] }
export interface Share { id: string; mode: "daily" | "grid"; day: string; score: number; total: number }
export type Career = Partial<Record<
  "games" | "passing_interceptions" | "passing_yards" | "passing_tds" | "rushing_yards" | "rushing_tds" |
  "receptions" | "receiving_yards" | "receiving_tds" | "def_sacks" | "def_interceptions" | "def_tackles" | "def_fumbles_forced", number>>;
export interface PlayerDetails {
  player_id: string; name: string; position: string; birth_date: string | null; headshot_url: string | null; credit?: string | null; credit_url?: string | null;
  active: boolean; first_season: number; last_season: number;
  teams: { season: number; season_type: string; team_id: string; games: number }[];
  career: { REG?: Career; POST?: Career };
}
export interface SearchHit { player_id: string; name: string; position: string; first_season: number; last_season: number }
export interface Reveal {
  player: PlayerDetails | null;
  accepted: { player_id: string; name: string; value: number; points: number }[] | null;
  eligible: { player_id: string; name: string; value: number }[] | null;
  eligible_count: number | null; connection?: string | null;
}
export interface ValidateResponse {
  result: Result; message: string; points: number; stats: Stats; attempts_left: number | null; round_over: boolean;
  player: { player_id: string; name: string; position: string } | null; value: number | null;
  played_for_team: boolean | null; reveal: Reveal | null;
}
export interface LeaderboardEntry { rank: number; mode: Mode; score: number; best_streak: number; correct: number; attempts: number; created_at: string }
export interface Meta {
  seasons: number[]; default_cutoff: number; data_release: string; imported_at: string;
  position_groups: string[]; difficulties: Difficulty[]; features?: string[];
}
export interface Category { key: string; label: string; unit: string; position_groups: string[] }
export type Keep = Partial<{ team: string; position: string; season: number; category: string; difficulty: string; player: string }>;
export type GenerateBody = Partial<Settings> & { mode: Mode; session_id?: string; keep?: Keep; avoid?: Keep; ahead?: boolean };

export class ApiError extends Error {
  constructor(public status: number, public detail: string) {
    super(friendly(detail, status));
  }
}

async function call<T>(path: string, init?: RequestInit & { json?: unknown; viaSite?: boolean }, again = true): Promise<T> {
  const asleep = again && !awake && !init?.method;
  // signed-in and account requests go through this website, where the sign-in cookie lives
  const me = signedIn();
  const own = init?.viaSite || me !== null || path.startsWith("/account") || path.startsWith("/boards");
  const headers: Record<string, string> = { ...(init?.headers as Record<string, string> | undefined) };
  if (init?.json !== undefined) headers["content-type"] = "application/json";
  if (own) headers["x-requested-with"] = "nfl-trivia";
  if (me) headers["x-csrf-token"] = me.csrf;
  // the server lets only the browser that started a round play it
  if (init?.method === "POST" || /^\/(game\/session|dreamteam\/search)/.test(path)) headers["x-player"] ??= playerId();
  let res: Response;
  try {
    res = await fetch((own ? "/api" : API_URL) + path, {
      ...init,
      headers,
      body: init?.json === undefined ? undefined : JSON.stringify(init.json),
    });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    if (asleep && (await wake())) return call<T>(path, init, false);
    throw new ApiError(0, "Could not reach the game server. Check it is running, then retry.");
  }
  if (!res.ok) {
    if (asleep && [502, 503, 504].includes(res.status) && (await wake())) return call<T>(path, init, false);
    const body = await res.json().catch(() => null);
    const d = body?.detail;
    throw new ApiError(res.status, typeof d === "string" ? d : `Request failed (${res.status}).`);
  }
  return (res.status === 204 ? undefined : res.json()) as Promise<T>;
}

const post = <T>(path: string, json: unknown) => call<T>(path, { method: "POST", json });

export type ReportReason = "wrong_answer" | "bad_photo" | "unclear" | "other";
export interface Gift { level: number; coins: number; pack: string | null }
export interface Progress {
  next_gift?: Gift | null; unclaimed?: Gift[]; days_played?: number; best_day_streak?: number; howto?: boolean;
  xp: number; level: number; title: string; level_xp: number; level_need: number; streak: number; multiplier: number;
  best_streak: number; day_streak: number; freezes: number; rounds: number; correct: number;
  modes: Record<string, { rounds: number; correct: number; best_xp: number; best_streak: number }>; imported: boolean;
  avatar?: Look | null; next_unlock?: number | null; quests?: Quest[]; difficulty?: Level;
}
export interface Quest { title: string; value: number; goal: number; weekly: boolean; xp: number }
export interface Lineup { percent: number; grade: string; day: string; players: string[] }
export interface Trophy { group: string; title: string; text: string; earned: string | null; rarity: number | null }
export interface Card {
  player_id: string; name: string; position: string | null; team: string | null; years: string;
  headshot_url: string | null; credit?: string | null; credit_url?: string | null; tier: string; stats: string[];
}
export interface UCardSummary {
  card_id: string; player_id: string; display_name: string; position: string; group: string | null; team: string | null;
  series: string; season_year: number | null; rating: number; rarity: string;
  stats?: Record<"str" | "spd" | "skl" | "def" | "clt", number> | null; // null until the v1.5.0 data reload
}
export interface OwnedCard extends UCardSummary { quantity: number; level: number; shown: number; used: number; source: string; acquired_at: string; colors?: [string | null, string | null] | null; picture: string | null; credit: string | null; credit_url: string | null }
export interface AlbumSlot { no: number; card_id: string; display_name: string; position: string; team: string | null }
export interface AlbumPage { key: string; title: string; series: string; slots: AlbumSlot[] }
export interface Rewards { coins: number; packs: string[]; pages: string[] }
export interface WaitingPack { id: string; title: string; size: number }
export interface CardBonus { player: string; rarity: string; xp: number }
export interface Collection { cards: OwnedCard[]; pages: AlbumPage[]; unique: number; copies: number; training: number; coins: number; rewards: Rewards | null; costs: { points: number[]; coins: number[]; per_duplicate: Record<string, number> } }
export interface Pack {
  pack: string; title: string; price: number; size: number; guarantee: string; series: string;
  rarities: string[]; odds: number[]; first_card_odds: number[];
}
export interface Shop { coins: number; waiting?: WaitingPack[]; packs: Pack[] }
export interface Opened {
  paid?: boolean; // set by the page: bought, so seeing it clears the recovery key
  coins: number; replay: boolean; owned?: number; total?: number; cards: (UCardSummary & { new?: boolean; points?: number })[] }
export interface SquadSlot { slot: string; accepts: string[]; card: (UCardSummary & { shown: number; level: number }) | null; power: number }
export interface Squad { slots: SquadSlot[]; overall: number; weights: Record<string, number> }
export interface MatchCard { card_id: string; name: string; position: string; rating: number; level: number; rarity: string }
export type MatchLineup = Partial<Record<string, MatchCard>>;
export interface Foe { name: string; flavor: string; slots: MatchLineup; power: number; home?: boolean }
export type Caps = Record<"xp" | "training" | "packs", { cap: number; left: number }>;
export interface Paid { coins: number; xp: number; training: number; packs: string[]; capped?: boolean; notes?: string[]; gifts?: Gift[] }
export interface Pairing { slot: string; ours: number; theirs: number; boost: number; name: string | null; their_name: string | null; rating: number; their_rating: number }
export interface Play { quarter: number; ours: boolean; kind: string; text: string; score: [number, number] }
export interface GameResult { won: boolean; score: [number, number]; chance: number; power: number; their_power: number; breakdown: Pairing[]; clutch?: { moments: string[]; bonus: number }; recap: Play[]; rewards: Paid }
export interface NextGame { game: number; round: string; playoff: boolean; opponent: Foe; home: boolean; lineup: MatchLineup; power: number; started: boolean; clutch: Clutch | null }
export interface Standing { name: string; you: boolean; wins: number; losses: number; rank: number }
export interface Clutch { moments: string[]; asked: boolean; earned: boolean; open: Challenge | null }
export interface SeasonView {
  recap?: { number: number; wins: number; losses: number; champion: boolean; rewards: { coins: number; xp: number; training: number }; standouts: { name: string; margin: number }[] };
  season: null | { number: number; difficulty: Level; wins: number; losses: number; playoff_wins_needed: number; next: NextGame; standings: Standing[];
    games: { game: number; round: string; opponent: string; home: boolean; won: boolean; score: [number, number] }[] };
  history: { number: number; status: "active" | "finished" | "abandoned"; wins: number; losses: number; champion: boolean }[];
  caps: Caps; squad: { power: number; empty: number };
}
export interface Played { game: number; round: string; opponent: Foe; lineup: MatchLineup; result: GameResult; champion: boolean; season_over: boolean; overview: SeasonView }
export type Stat = "str" | "spd" | "skl" | "def" | "clt";
export interface BattleCard extends MatchCard { player_id: string; picture: string | null; credit: string | null; credit_url: string | null; values: Record<Stat, number> }
export interface Round { stat: Stat; mine: string; theirs: BattleCard; mine_value: number; theirs_value: number; winner: "you" | "them" | "draw" }
export interface Battle {
  id: string; kind: "campaign" | "online" | "practice"; stage: number | null; name: string; boss: boolean; hand: BattleCard[]; rounds: Round[];
  stat: Stat | null; stats?: Stat[]; score: [number, number]; of: number; done: boolean; result: "won" | "lost" | "draw" | null; stars: number | null;
  first: boolean | null; rewards: Paid | null; trophies: number | null; forfeit: boolean | null;
}
export interface Fought {
  at: string; day: string; kind: Battle["kind"]; name: string; stage: number | null; result: "won" | "lost" | "draw"; score: [number, number];
  card: string | null; stat: Stat | null; coins: number; xp: number; trophies: number | null;
}
export interface Ranked { rank: number; name: string; trophies: number; you: boolean }
export interface BattleView {
  stages: number; cleared: Record<string, number>; next: number; bosses: Record<string, string>; battle: Battle | null; caps: Caps;
  history?: Fought[]; hand: BattleCard[]; size: number; online: { recent?: { name: string; result: string; trophies: number; day: string }[]; signed_in: boolean; trophies: number; week: Ranked[]; all: Ranked[] } | null;
}
export interface RollAttempt {
  id: string; day: string; ranked: boolean; title: string; hint: string; difficulty: string;
  slots: { hint: string; name: string | null; missed?: boolean; letter?: string; headshot_url?: string | null; color?: string | null }[];
  streak: number; extra: number; hint_used: boolean; hint_cost: number; found: number; total: number; score: number;
  ends_at: string; server_now: string; seconds: number; done: boolean; rule: string | null; source: string | null; paid: Paid | null;
}
export interface RollCall {
  day: string; title: string; difficulty: string; total: number; seconds: number; status: "new" | "running" | "done";
  found: number; score: number; attempt: RollAttempt | null; archive: string[];
}
export interface RollChoice { player_id: string; name: string; position: string | null; first_season: number | null; last_season: number | null }
export interface RollGuess { result: "correct" | "repeat" | "wrong" | "choose" | "vague"; choices?: RollChoice[]; attempt: RollAttempt }
export interface RollBoard { today: RollRank[]; all: RollRank[]; signed_in: boolean }
export interface RollRank { rank: number; name: string; score: number; you: boolean }
export interface StatLine { label: string; value: number }
export interface UCard extends UCardSummary {
  team_name: string | null; team_color: string | null; team_color2: string | null;
  attributes: { label: string; value: number }[]; season_line: StatLine[]; career_line: StatLine[];
  history: string; table: Record<string, number | string | null>[]; columns: { label: string; key: string }[];
  rating_source: string; formula: string; headshot: string | null;
  photo: { url: string; author: string; license: string; page_url: string } | null;
}
export interface Completion { key: string; owned: number; total: number }
export interface CardBook { cards: Card[]; positions: Completion[]; teams: Completion[] }
export interface AvatarState {
  avatar: Record<string, number | string>; level: number; locks: Record<string, (number | null)[]>; favorite_team: string | null;
}
export interface Today {
  day: string; coins: number; streak: number; played_today: boolean;
  goals: { key: string; title: string; value: number; goal: number; coins: number; claimed: boolean }[];
  bests: { run: number; season_wins: number; trophies: number }; collection: { owned: number; total: number };
}
export interface Reward { collection?: { owned: number; total: number } | null; points?: number; day_up?: boolean; xp: number; correct: number; level_up: boolean; progress: Progress; achievements?: string[]; quests?: string[]; card_bonus?: CardBonus[]; coins?: number; gifts?: Gift[]; streak_pack?: string | null; coins_total?: number | null; pack_price?: number | null }

const PLAYER = "nfl-trivia-player";
/** This browser's anonymous progress record. Only the server writes to it. */
function playerId() {
  let id = localStorage.getItem(PLAYER);
  if (!id) localStorage.setItem(PLAYER, (id = crypto.randomUUID()));
  return id;
}
let arcade: Promise<boolean> | null = null;
const arcadeOn = () => (arcade ??= call<Meta>("/meta").then((m) => !!m.features?.includes("arcade"), () => { arcade = null; return false; }));
const mine = <T>(path: string, json?: unknown) =>
  call<T>(path, { headers: { "x-player": playerId() }, ...(json === undefined ? {} : { method: "POST", json }) });

/** The remembered level, or undefined while the feature is off. Every mode start sends it unless the player chose another. */
let level: Promise<Level | undefined> | null = null;
const chosen = () => (level ??= call<Meta>("/meta").then((m) => (m.features?.includes("difficulty") ? mine<Progress>("/progress").then((p) => p.difficulty) : undefined)).catch(() => { level = null; return undefined; }));

/** Every finished round passes through here: claim its XP and tell the page. Never fails the round. */
async function paid<T>(challenge_id: string, result: T): Promise<T> {
  if (await arcadeOn()) {
    mine<Reward>("/progress/claim", { challenge_id }).then(
      (r) => window.dispatchEvent(new CustomEvent("reward", { detail: { ...r, challenge_id } })),
      () => {},
    );
  }
  return result;
}
/** A new account takes over what this browser earned, once; the browser then starts a fresh record. */
async function adopt(profile: Profile): Promise<Profile> {
  if (localStorage.getItem(PLAYER) && (await arcadeOn())) {
    try {
      // the profile is not stored yet, so send its token here
      await call("/progress/import", { method: "POST", json: { player: playerId() }, headers: { "x-csrf-token": profile.csrf, "x-requested-with": "nfl-trivia" }, viaSite: true });
      localStorage.removeItem(PLAYER);
    } catch { /* nothing to import */ }
  }
  return profile;
}
/** Every mode's answers and reveals pass through here, so their sounds are decided in one place. */
const heard = <T>(request: Promise<T>, of: (r: T) => Cue | null) => request.then((r) => { const c = of(r); if (c) cue(c); return r; });
const qs = (o: Record<string, string | number | undefined>) =>
  "?" + new URLSearchParams(Object.entries(o).filter(([, v]) => v !== undefined).map(([k, v]) => [k, String(v)]));

/** A purchase or opening changes the wallet the header shows. */
const spent = <T>(request: Promise<T>) => request.then((r) => { window.dispatchEvent(new Event("wallet")); return r; });

export const api = {
  meta: () => call<Meta>("/meta", { signal: AbortSignal.timeout(30_000) }), // a hung one is asked again
  categories: () => call<Category[]>("/stats/categories"),
  teams: () => call<Team[]>("/teams"),
  search: (q: string, signal?: AbortSignal) => call<SearchHit[]>("/players/search" + qs({ q }), { signal }),
  session: (id: string) => call<SessionDetail>(`/game/session/${encodeURIComponent(id)}`),
  // Career Detective starts its own rounds; guesses and the reveal use the shared endpoints.
  level: chosen,
  setDifficulty: (difficulty: Level) => { level = Promise.resolve(difficulty); return mine<Progress>("/progress/difficulty", { difficulty }); },
  generate: async (b: GenerateBody) => {
    const d = b.difficulty ?? (b.session_id ? undefined : await chosen()); // a running session keeps its own
    return b.mode === "career_detective"
      ? post<Challenge>("/detective/start", { difficulty: d, session_id: b.session_id, ahead: b.ahead })
      : post<Challenge>("/game/generate", { ...b, difficulty: d });
  },
  clue: (challenge_id: string) => post<{ clues: Clue[]; total: number }>("/detective/clue", { challenge_id }),
  next: (session_id: string) => post<Challenge>("/game/next", { session_id }),
  validate: (challenge_id: string, a: { answer?: string; player_id?: string }) =>
    heard(post<ValidateResponse>("/game/validate", { challenge_id, ...a }), (r) =>
      r.result === "correct" ? (r.stats.streak >= 3 ? "streak" : "correct") : r.result === "incorrect" ? "wrong" : r.round_over ? "end" : null)
      .then((r) => (r.round_over ? paid(challenge_id, r) : r)),
  reveal: (challenge_id: string) => heard(post<Reveal>("/game/reveal", { challenge_id }), () => "reveal").then((r) => paid(challenge_id, r)),
  endlessNext: async (session_id?: string) => post<Run>("/endless/next", { session_id, ...(session_id ? {} : { difficulty: (await chosen()) ?? "easy" }) }),
  endlessState: (session_id: string) => post<Run>("/endless/state", { session_id }),
  connections: async (b: { session_id?: string; difficulty?: string; daily?: boolean; ahead?: boolean }) => post<Challenge>("/connections/start", { ...b, difficulty: b.daily ? undefined : b.difficulty ?? await chosen() }),
  dreamOptions: () => call<{ themes: string[] }>("/dreamteam/options"),
  dreamStart: async (b: { constraint: string; theme?: string; timed: boolean; session_id?: string }) => post<Lineup>("/dreamteam/start", { ...b, difficulty: await chosen() }),
  dreamSearch: (challenge_id: string, slot: SlotName, q: string, signal?: AbortSignal) =>
    call<SearchHit[]>("/dreamteam/search" + qs({ challenge_id, slot, q }), { signal }),
  dreamPick: (challenge_id: string, slot: SlotName, a: { answer?: string; player_id?: string }) =>
    heard(post<{ ok: boolean; reason: string | null; picks: Lineup["picks"] }>("/dreamteam/pick", { challenge_id, slot, ...a }), (r) => (r.ok ? "correct" : "wrong")),
  dreamFinish: (challenge_id: string) => heard(post<LineupResult>("/dreamteam/finish", { challenge_id }), () => "end").then((r) => paid(challenge_id, r)),
  spinStart: async (b: { pack: string; daily: boolean; double?: boolean }) => post<Spin>("/dreamteam/spin/start", { ...b, difficulty: b.daily ? undefined : await chosen() }),
  respin: (challenge_id: string) => post<Spin>("/dreamteam/spin/respin", { challenge_id }),
  spinPick: (challenge_id: string, slot: SlotName, a: { answer?: string; player_id?: string }) =>
    heard(post<SpinPick>("/dreamteam/spin/pick", { challenge_id, slot, ...a }), (r) => (r.ok ? "correct" : "wrong")),
  report: (challenge_id: string, reason: ReportReason) => post<void>("/game/report", { challenge_id, reason }),
  gridState: (challenge_id: string) => post<Grid>("/grid/state", { challenge_id }),
  spinState: (challenge_id: string) => post<Spin>("/dreamteam/spin/state", { challenge_id }),
  gridStart: async (session_id?: string, daily?: boolean) => post<Grid>("/grid/start", { session_id, daily, difficulty: daily ? undefined : await chosen() }),
  dailyState: (session_id?: string) => post<DailyState>("/daily/state", { session_id }),
  dailyRun: (session_id?: string) => post<DailyRun>("/daily/run", { session_id }),
  share: (session_id: string, kind: Share["mode"]) => post<Share>("/daily/share", { session_id, kind }),
  readShare: (id: string) => call<Share>(`/share/${encodeURIComponent(id)}`),
  gridGuess: (challenge_id: string, row: number, col: number, a: { answer?: string; player_id?: string }) =>
    heard(post<Grid & { result: "correct" | "incorrect" | "rejected"; message: string }>("/grid/guess", { challenge_id, row, col, ...a }), (r) => (r.over ? "end" : r.result === "correct" ? "correct" : "wrong")).then((r) => (r.over ? paid(challenge_id, r) : r)),
  gridFinish: (challenge_id: string) => heard(post<Grid>("/grid/finish", { challenge_id }), () => "end").then((r) => paid(challenge_id, r)),
  progress: () => mine<Progress>("/progress"),
  howtoSeen: () => mine<Progress>("/progress/howto", {}),
  avatar: () => mine<AvatarState>("/avatar"),
  trophies: () => mine<Trophy[]>("/quests/trophies"),
  lineups: () => mine<Lineup[]>("/progress/lineups"),
  cards: () => mine<CardBook>("/cards"),
  ultimateCards: () => call<UCardSummary[]>("/ultimate/cards"),
  collection: () => mine<Collection>("/ultimate/collection", {}),
  shop: () => mine<Shop>("/packs"),
  today: () => mine<Today>("/today"),
  claimGifts: () => spent(mine<Progress>("/progress/gifts/claim", {})),
  claimGoal: (key: string) => spent(mine<Today>("/today/claim", { key })),
  /** `key` makes a retry safe: the same key never charges or grants twice. */
  buyPack: (pack: string, key: string) =>
    spent(call<Opened>(`/packs/${encodeURIComponent(pack)}/buy`, { headers: { "x-player": playerId(), "idempotency-key": key }, method: "POST", json: {} })),
  paidPack: (key: string) => mine<Opened>(`/packs/opening/${encodeURIComponent(key)}`),
  openFree: (id: string) => spent(mine<Opened>(`/packs/open/${encodeURIComponent(id)}`, {})),
  owned: () => mine<string[]>("/ultimate/owned"),
  convertCard: (id: string) => mine<{ gained: number; training: number }>(`/ultimate/cards/${encodeURIComponent(id)}/convert`, {}),
  upgradeCard: (id: string, to_level: number) => mine<{ level: number; training: number; coins: number; rewards: Rewards }>(`/ultimate/cards/${encodeURIComponent(id)}/upgrade`, { to_level }),
  squad: () => mine<Squad>("/squad"),
  saveSquad: (slots: Record<string, string | null>) => mine<Squad>("/squad", { slots }),
  autoSquad: () => mine<Squad>("/squad/auto", {}),
  season: () => mine<SeasonView>("/season"),
  rollcall: () => mine<RollCall>("/rollcall"),
  rollcallStart: (day?: string) => mine<RollAttempt>("/rollcall/start", { day }),
  rollcallGuess: (attempt: string, said: { text?: string; player_id?: string }) => mine<RollGuess>("/rollcall/guess", { attempt, ...said }),
  rollcallHint: (attempt: string) => mine<RollAttempt>("/rollcall/hint", { attempt }),
  rollcallFinish: (attempt: string, expired = false) => mine<RollAttempt>("/rollcall/finish", { attempt, expired }),
  rollcallBoard: () => mine<RollBoard>("/rollcall/board"),
  seasonStart: () => mine<SeasonView>("/season/start", {}),
  seasonGame: () => mine<SeasonView>("/season/game", {}),
  seasonQuestion: () => mine<Challenge>("/season/question", {}),
  seasonPlay: (season: number, game: number) => mine<Played>("/season/play", { season, game }),
  seasonSim: (season: number, game: number) => mine<{ played: number; overview: SeasonView }>("/season/sim", { season, game }),
  seasonAbandon: () => mine<SeasonView>("/season/abandon", {}),
  battles: () => mine<BattleView>("/battles"),
  battleStart: (stage: number) => mine<BattleView>("/battles/start", { stage }),
  battleHand: (cards: string[]) => mine<BattleView>("/battles/hand", { cards }),
  battleMatch: () => mine<BattleView>("/battles/match", {}),
  battleLock: (battle: string, round: number, card: string, stat?: string) => mine<BattleView>("/battles/lock", { battle, round, card, stat }),
  battleForfeit: (battle: string) => mine<BattleView>("/battles/forfeit", { battle }),
  squadFromDreamTeam: () => mine<Record<string, string | null>>("/squad/from-dream-team"),
  ultimateCard: (id: string) => call<UCard>(`/ultimate/cards/${encodeURIComponent(id)}`),
  saveAvatar: (look: AvatarState["avatar"]) => mine<AvatarState>("/avatar", look),
  me: () => call<Profile>("/account/me"),
  signup: (username: string, password: string) => post<Profile>("/account/signup", { username, password }).then(adopt),
  login: (username: string, password: string) => post<Profile>("/account/login", { username, password }),
  logout: () => post<void>("/account/logout", {}),
  changePassword: (password: string, new_password: string) => post<Profile>("/account/password", { password, new_password }),
  deleteAccount: (password: string) => post<void>("/account/delete", { password }),
  board: (mode: string, period: string, difficulty?: string) => call<Board>("/boards" + qs({ mode, period, difficulty })),
  leaderboard: (limit = 10) => call<LeaderboardEntry[]>("/leaderboard" + qs({ limit })),
};
