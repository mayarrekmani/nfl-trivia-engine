// Mode 3, NFL Roulette: R14-R16 (six wheels, locks, rerolls, valid combinations) plus the shared round rules.
import type { Page, Response } from "@playwright/test";
import {
  acceptedName, answer, answerBox, candidates, eligibleOf, expect, expectSeen, league, metaLoaded, noHorizontalOverflow, roundOver, scoreboard,
  startStat, submitWithEnter, test, type StatChallenge,
} from "./helpers";
import { API } from "./env";

test.use({ reducedMotion: "reduce" });

const PATH = "/wheels";
const SPIN = "Spin";
const WHEELS = ["Team", "Player", "Position", "Season", "Category", "Difficulty"] as const;
type Wheel = (typeof WHEELS)[number];
const wheel = (page: Page, w: Wheel) => page.getByRole("group", { name: `${w} wheel` });
const lock = (page: Page, w: Wheel) => page.getByRole("button", { name: `Lock ${w.toLowerCase()}` });
const reroll = (page: Page, w: Wheel) => page.getByRole("button", { name: `Reroll ${w.toLowerCase()}` });
const respin = (page: Page) => page.getByRole("button", { name: "Respin unlocked wheels" });
const isGenerate = (r: Response) => r.url().endsWith("/game/generate") && r.request().method() === "POST";
const spin = (page: Page, round: "One answer" | "Unlimited answers" | "Timed" = "One answer", limit?: number) =>
  startStat(page, PATH, { round, limit }, SPIN);

/** What each wheel shows, read from its accessible text ("Team: Name, locked"). */
async function values(page: Page): Promise<Record<Wheel, string>> {
  const out = {} as Record<Wheel, string>;
  for (const w of WHEELS) {
    const t = (await wheel(page, w).locator(".sr-only").innerText()).replace(", locked", "");
    out[w] = t.slice(w.length + 2);
  }
  return out;
}

/** Clicks and returns the challenge of the generate call that succeeded. */
async function act(page: Page, click: () => Promise<void>): Promise<StatChallenge> {
  const done = page.waitForResponse((r) => isGenerate(r) && r.status() === 201);
  await click();
  return (await (await done).json()) as StatChallenge;
}

async function categoryLabels(page: Page): Promise<Record<string, string>> {
  const cats = (await (await page.request.get(`${API}/stats/categories`)).json()) as { key: string; label: string }[];
  return Object.fromEntries(cats.map((c) => [c.key, c.label]));
}

test("R14 the spin shows six wheels whose values match the challenge", async ({ page }) => {
  const ch = await spin(page);
  const v = await values(page);
  const labels = await categoryLabels(page);
  expect(v.Team).toBe(ch.team!.name);
  expect(v.Player).toBe(ch.reference_player!.name);
  expect(v.Position).toBe(ch.position);
  expect(v.Season).toBe(String(ch.season));
  expect(v.Category).toBe(labels[ch.stat_category]);
  expect(v.Difficulty.toLowerCase()).toBe(ch.difficulty);
  await expect(page.getByRole("list", { name: /Wheels/ }).or(page.getByRole("region", { name: "Wheels" }))).toBeVisible();
});

test("R15 a lock holds its wheel through respins", async ({ page }) => {
  const first = await spin(page);
  await lock(page, "Team").click();
  await lock(page, "Season").click();
  await expect(lock(page, "Team")).toHaveAttribute("aria-pressed", "true");
  await expect(wheel(page, "Team")).toContainText("Locked");
  for (let i = 0; i < 4; i++) {
    const ch = await act(page, () => respin(page).click());
    expect(ch.team!.team_id).toBe(first.team!.team_id);
    expect(ch.season).toBe(first.season);
  }
  await lock(page, "Team").click();
  await expect(lock(page, "Team")).toHaveAttribute("aria-pressed", "false");
});

test("R15 rerolling a wheel changes it, and the player follows", async ({ page }) => {
  let prev = await spin(page, "Unlimited answers");
  for (const w of ["Team", "Position", "Season", "Category", "Player"] as const) {
    const ch = await act(page, () => reroll(page, w).click());
    const field = {
      Team: ch.team!.team_id !== prev.team!.team_id,
      Position: ch.position !== prev.position,
      Season: ch.season !== prev.season,
      Category: ch.stat_category !== prev.stat_category,
      Player: ch.reference_player!.name !== prev.reference_player!.name,
    }[w];
    expect(field, `${w} changed`).toBe(true);
    if (w === "Position") {
      // the reference player belongs to the new position
      const p = league().players.find((x) => x.display_name === ch.reference_player!.name && x.position_group === ch.position);
      expect(p, "the player follows the position").toBeTruthy();
    }
    prev = ch;
  }
});

test("R15 rerolling any wheel never moves a locked one", async ({ page }) => {
  const first = await spin(page, "Unlimited answers");
  await lock(page, "Team").click();
  await lock(page, "Season").click();
  for (const w of ["Position", "Category", "Player"] as const) {
    // a refused reroll retries with more wheels free; the last try keeps only the two locked ones
    const done = page.waitForResponse((r) => isGenerate(r) &&
      (r.status() === 201 || Object.keys((r.request().postDataJSON() as { keep: object }).keep).length === 2));
    await reroll(page, w).click();
    const res = await done;
    if (res.status() === 409) { // nothing else fits the locked pair
      await expect(page.getByRole("alert").filter({ hasText: /No other .* fits/ })).toBeVisible();
      continue;
    }
    const ch = (await res.json()) as StatChallenge;
    expect(ch.team!.team_id).toBe(first.team!.team_id);
    expect(ch.season).toBe(first.season);
  }
  await expect(reroll(page, "Team")).toHaveAttribute("aria-disabled", "true");
});

test("R16 an impossible lock explains itself and leaves the round open", async ({ page }) => {
  // With every other wheel locked the tier is fixed by the reference player's value. In a
  // very small pool two tier bands overlap and the reroll works, so draw again until it cannot.
  let first = await spin(page, "Unlimited answers");
  for (let attempt = 0; ; attempt++) {
    for (const w of ["Team", "Player", "Position", "Season", "Category"] as const) await lock(page, w).click();
    const answered = page.waitForResponse(isGenerate);
    await reroll(page, "Difficulty").click();
    if ((await answered).status() === 409 || attempt === 4) break;
    first = await spin(page, "Unlimited answers");
  }
  const alert = page.getByRole("alert").filter({ hasText: /No other difficulty fits/ });
  await expect(alert).toBeVisible();
  await expect(alert).not.toContainText("no_valid_combination");
  await expect(alert).toContainText("still open");
  await expect(answerBox(page)).toBeVisible();
  expect((await values(page)).Player).toBe(first.reference_player!.name);
  await page.getByRole("button", { name: "Release all locks" }).click();
  await expect(lock(page, "Player")).toHaveAttribute("aria-pressed", "false");
});

test("R15 rerolls close after the first answer", async ({ page }) => {
  const ch = await spin(page, "Unlimited answers");
  const wrong = candidates(ch).find((c) => c.uniq && c.val < ch.threshold)!;
  await answer(page, wrong.display_name);
  await expect(page.getByText("Rerolls closed after your first answer", { exact: false })).toBeVisible();
  for (const w of WHEELS) await expect(reroll(page, w)).toHaveAttribute("aria-disabled", "true");
  await expect(respin(page)).toHaveAttribute("aria-disabled", "true");
});

test("R12 R17 correct answer scores, ends a one-answer round and reveals", async ({ page }) => {
  const ch = await spin(page);
  const name = acceptedName(ch);
  await answer(page, name);
  await expect(roundOver(page)).toBeVisible();
  await expect(page.getByText("You named a player who fits.")).toBeVisible();
  await expect(scoreboard(page)).toContainText(/\d{3}/);
  await expect(page.getByRole("table", { name: "Your answers" })).toContainText(name);
  await expect(page.getByRole("table", { name: /Best answers/ })).toBeVisible();
});

test("a wrong answer is explained and three wrong answers reveal", async ({ page }) => {
  const ch = await spin(page);
  const wrong = candidates(ch).filter((c) => c.uniq && c.val < ch.threshold).slice(0, 3);
  await answer(page, wrong[0].display_name);
  await expect(page.getByText("does not count", { exact: false }).first()).toBeVisible();
  for (const w of wrong.slice(1)) await answer(page, w.display_name);
  await expect(roundOver(page)).toBeVisible();
  await expect(page.getByText("Here are the best answers.")).toBeVisible();
});

test("R12 a timed round ends by itself", async ({ page }) => {
  test.setTimeout(75_000);
  await spin(page, "Timed", 15);
  await expect(roundOver(page)).toBeVisible({ timeout: 40_000 });
  await expect(page.getByText("Time. The round is over.")).toBeVisible();
  await expect(answerBox(page)).toHaveCount(0);
});

test("R38 the round is playable with the keyboard alone", async ({ page }) => {
  const ch = await spin(page);
  const name = acceptedName(ch);
  await expect(answerBox(page)).toBeFocused();
  for (let i = 0; i < 40 && !(await lock(page, "Team").evaluate((el) => el === document.activeElement)); i++)
    await page.keyboard.press("Shift+Tab"); // the wheels sit above the answer box
  await page.keyboard.press("Space");
  await expect(lock(page, "Team")).toHaveAttribute("aria-pressed", "true");
  await answerBox(page).focus();
  await page.keyboard.type(name);
  await submitWithEnter(page);
  await expect(roundOver(page)).toBeFocused();
});

test("R38 nothing overflows horizontally in any state", async ({ page }) => {
  await page.goto(PATH);
  await noHorizontalOverflow(page);
  await spin(page, "Unlimited answers").catch(() => undefined);
  await noHorizontalOverflow(page);
  await answer(page, "Zzyzx Nobodyman");
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeVisible();
  await noHorizontalOverflow(page);
});

test("R37 no response before the round ends names an eligible player, except one the user named", async ({ page, net }) => {
  let ch = await spin(page, "Unlimited answers");
  for (let i = 0; i < 15 && eligibleOf(ch).filter((c) => c.uniq).length < 2; i++)
    ch = await act(page, () => respin(page).click());
  const named = eligibleOf(ch).find((c) => c.uniq)!;
  await answer(page, named.display_name);
  await expect(page.getByText(`Good: ${named.display_name}`, { exact: false }).first()).toBeVisible();
  const others = eligibleOf(ch).filter((c) => c.player_id !== named.player_id);
  expect(others.length).toBeGreaterThan(0);
  const before = (await net.bodies()).filter((b) => !b.url.includes("/players/search"));
  for (const b of before)
    for (const e of others) {
      expect(b.body, b.url).not.toContain(e.player_id);
      // the reference player is shown by name, and may have an eligible namesake
      if (e.display_name !== ch.reference_player?.name) expect(b.body, b.url).not.toContain(e.display_name);
    }
  const hidden = others.find((e) => e.display_name !== ch.reference_player?.name);
  if (hidden) expect(await page.content()).not.toContain(hidden.display_name);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeVisible();
  await expectSeen(net, others[0].player_id);
});

test("R39 an unreachable API shows an error and retry recovers", async ({ page, net }) => {
  await page.goto(PATH);
  await metaLoaded(page);
  net.down = true;
  await page.getByRole("button", { name: SPIN }).click();
  const alert = page.getByRole("alert").filter({ hasText: "Could not reach" });
  await expect(alert).toBeVisible();
  net.down = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(answerBox(page)).toBeVisible();
});

test("R38 normal motion lands every wheel", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await spin(page);
  for (const w of WHEELS) await expect(wheel(page, w)).toHaveAttribute("aria-busy", "false", { timeout: 10_000 });
  await expect(answerBox(page)).toBeVisible();
});
