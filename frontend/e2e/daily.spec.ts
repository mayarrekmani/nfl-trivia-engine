import axeCore from "axe-core";
import { execFileSync } from "node:child_process";
import type { Page } from "@playwright/test";
import { answer, answerBox, expect, isUnique, league, noHorizontalOverflow, roundOver, suggestion, test } from "./helpers";
import { PY, backendDir, e2eDatabaseUrl } from "./env";

const start = (page: Page) => page.getByRole("button", { name: /^(Start the run|Carry on)$/ });

/** Passes the step on the table, then goes on. */
async function pass(page: Page) {
  await page.getByRole("button", { name: "Pass (costs a life)" }).click();
  await expect(roundOver(page)).toBeVisible(); // R107: the result shows before the next round
  await page.getByRole("button", { name: /^(Next question|See the leaderboard)$/ }).click();
}

/** Loses all three lives; the end of a run opens the leaderboard by itself. */
async function loseRun(page: Page, lives = 3) {
  if (lives === 3) await start(page).click(); // otherwise the run is already open
  for (let i = 0; i < lives; i++) await pass(page);
  await expect(page).toHaveURL(/\/leaderboard$/);
  await page.goto("/daily");
}

test("R700 R701 a run: three lives, on to the leaderboard, a spoiler-free result, no streak for passing", async ({ page }, info) => {
  await page.goto("/daily");
  await expect(page.getByText("Streak: 0 days.")).toBeVisible();
  await start(page).click();
  await expect(page.getByText("Lives 3 of 3")).toBeVisible();
  await expect(answerBox(page)).toBeVisible();
  await noHorizontalOverflow(page);
  await page.reload(); // an open step is the same step again
  await start(page).click();
  await expect(page.getByText("Question 1")).toBeVisible();
  await pass(page);
  await expect(page.getByText("Lives 2 of 3")).toBeVisible();
  await loseRun(page, 2);
  await expect(page.getByRole("heading", { name: "Today's run: 0 points" })).toBeVisible();
  await expect(start(page)).toHaveCount(0);
  await expect(page.getByText("Streak: 0 days.")).toBeVisible();
  await expect(page.getByText(/Next daily in \d+:\d\d:\d\d/)).toBeVisible();
  await page.getByRole("button", { name: "Copy result" }).click();
  const shared = page.getByRole("textbox", { name: "Result to share" });
  await expect(shared).toHaveValue(/Daily \d{4}-\d\d-\d\d: 0\/3\n🟥🟥🟥\nhttp.*\/s\/[\w-]+$/u);
  await noHorizontalOverflow(page);
  await page.screenshot({ path: `test-results/daily-${info.project.name}.png`, fullPage: true });
});

test("R701 the player's own row is marked on today's board", async ({ page }, info) => {
  const name = `run_${info.project.name}_${info.retry}`;
  await page.goto("/account");
  await page.getByRole("button", { name: "I need an account" }).click();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill("a long test password");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  await page.goto("/daily");
  const dealt = page.waitForResponse((r) => r.url().endsWith("/daily/run"));
  await start(page).click();
  const id = (await (await dealt).json()).challenge.challenge_id as string;
  const out = execFileSync(PY, ["tests/seed_e2e.py", "--answer", id], { cwd: backendDir, env: { ...process.env, DATABASE_URL: e2eDatabaseUrl() } });
  const who = JSON.parse(out.toString().trim().split("\n").at(-1)!) as { name: string; player_id: string };
  await page.waitForTimeout(2100); // an answer faster than a person can read does not rank
  await (await suggestion(page, who.name, who.player_id)).click();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByText("Question 2")).toBeVisible();
  for (let i = 0; i < 3; i++) await pass(page);
  await expect(page).toHaveURL(/\/leaderboard$/);
  await expect(page.locator("tr.mine")).toContainText(`${name} (you)`);
  await expect(page.locator("tr.mine")).toBeInViewport();
  await page.getByLabel("All-time").check();
  await expect(page.locator("tr.mine")).toContainText(name);
  await noHorizontalOverflow(page);
});

test("R57 yesterday's streak grows, an older one restarts", async ({ page }) => {
  await page.goto("/daily");
  const today = (await page.getByText(/^\d{4}-\d\d-\d\d\. Streak/).innerText()).slice(0, 10);
  const back = (n: number) => new Date(Date.parse(today) - n * 86_400_000).toISOString().slice(0, 10);
  const set = (last: string) => page.evaluate((v) => localStorage.setItem("nfl-trivia-streak", v), JSON.stringify({ last, count: 4 }));
  await set(back(2));
  await page.reload();
  await expect(page.getByText("Streak: 0 days.")).toBeVisible();
  await set(back(1));
  await page.reload();
  await expect(page.getByText("Streak: 4 days.")).toBeVisible();
  await start(page).click();
  await answer(page, league().players.find((p) => isUnique(p.display_name))!.display_name); // a real guess, right or wrong
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByText("Streak: 5 days.")).toBeVisible();
});

test("R59 the shared page shows the score and has a preview image", async ({ page, request }) => {
  await page.goto("/daily");
  await loseRun(page);
  await page.getByRole("button", { name: "Copy result" }).click();
  const url = (await page.getByRole("textbox", { name: "Result to share" }).inputValue()).split("\n").at(-1)!;
  await page.goto(url);
  await expect(page.getByRole("heading", { name: "0 of 3" })).toBeVisible();
  await expect(page.locator('meta[property="og:title"]')).toHaveAttribute("content", /I got 0\/3/);
  await expect(page.locator('meta[name="twitter:card"]')).toHaveAttribute("content", "summary_large_image");
  const image = new URL((await page.locator('meta[property="og:image"]').getAttribute("content"))!);
  const got = await request.get(image.pathname + image.search);
  expect(got.headers()["content-type"]).toBe("image/png");
  await page.evaluate(axeCore.source);
  const found = await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21aa"] })).violations.map((v) => v.id));
  expect(found).toEqual([]);
  await noHorizontalOverflow(page);
});
