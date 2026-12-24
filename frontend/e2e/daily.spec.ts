import axeCore from "axe-core";
import type { Page } from "@playwright/test";
import { answer, answerBox, expect, isUnique, league, noHorizontalOverflow, test } from "./helpers";

async function give(page: Page, n: number) {
  await page.getByRole("button", { name: `Play round ${n}` }).click();
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: "Round over" })).toBeVisible(); // R107: the result shows before the next round
  await page.getByRole("button", { name: "Next", exact: true }).click();
}

/** Sees a round through by guessing until it ends: only that counts toward a streak (R303). */
async function guessOut(page: Page, n: number) {
  await page.getByRole("button", { name: `Play round ${n}` }).click();
  await expect(answerBox(page)).toBeVisible();
  for (const p of league().players.filter((x) => isUnique(x.display_name))) {
    // the reply says whether the round ended; a fixed wait raced a slow server
    const reply = page.waitForResponse((r) => r.url().endsWith("/game/validate"));
    await answer(page, p.display_name);
    if (((await (await reply).json()) as { round_over: boolean }).round_over) break;
  }
  await page.getByRole("button", { name: "Next", exact: true }).click();
}

async function playAll(page: Page) {
  for (const n of [1, 2, 3]) await give(page, n);
  await expect(page.getByRole("heading", { name: "Today: 0 of 3" })).toBeVisible();
}

test("R57 R58 R303 given-up rounds give a spoiler-free result and a countdown, but no streak", async ({ page }, info) => {
  await page.goto("/daily");
  await expect(page.getByText("Streak: 0 days.")).toBeVisible();
  await page.getByRole("button", { name: "Play round 1" }).click();
  await expect(answerBox(page)).toBeVisible();
  await page.reload(); // an open round is the same round again
  await playAll(page);
  await expect(page.getByText("Streak: 0 days.")).toBeVisible();
  await expect(page.getByText(/Next daily in \d+:\d\d:\d\d/)).toBeVisible();
  await page.getByRole("button", { name: "Copy result" }).click();
  const shared = page.getByRole("textbox", { name: "Result to share" });
  await expect(shared).toHaveValue(/Daily \d{4}-\d\d-\d\d: 0\/3\n🟥🟥🟥\nhttp.*\/s\/[\w-]+$/u);
  await noHorizontalOverflow(page);
  await page.screenshot({ path: `test-results/daily-${info.project.name}.png`, fullPage: true });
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
  for (const n of [1, 2, 3]) await guessOut(page, n);
  await expect(page.getByText("Streak: 5 days.")).toBeVisible();
});

test("R59 the shared page shows the score and has a preview image", async ({ page, request }) => {
  await page.goto("/daily");
  await playAll(page);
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
