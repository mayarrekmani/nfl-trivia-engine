import { expect, noHorizontalOverflow, openStarter, test } from "./helpers";
import { execFileSync } from "node:child_process";
import type { Page } from "@playwright/test";
import { PY, backendDir, e2eDatabaseUrl } from "./env";

async function ready(page: Page) {
  await openStarter(page);
  await page.goto("/battles");
  await expect(page.getByRole("button", { name: "Fight stage 1" })).toBeEnabled();
}

/** Plays the best card for the called stat until the result shows. */
async function playOut(page: Page) {
  const result = page.getByRole("region", { name: "Result" });
  const picks = page.locator(".hand .pick");
  while (!(await result.isVisible())) {
    await expect(picks.first()).toBeVisible();
    const values = (await picks.locator("b").allInnerTexts()).map((t) => Number(t.split(" ")[1]));
    await picks.nth(values.indexOf(Math.max(...values))).click();
    await page.getByRole("button", { name: /^Lock in/ }).click();
    await page.getByRole("button", { name: /^(Next round|See the result)$/ }).click();
  }
}

test("R691 R695 a battle: nothing of theirs before the lock, keyboard play, result", async ({ page }) => {
  test.slow(); // a whole match: under a full parallel run it can pass 30 s
  await ready(page);
  await noHorizontalOverflow(page);
  const bodies: string[] = [];
  page.on("response", async (r) => {
    if (r.url().includes("/api/")) bodies.push(await r.text().catch(() => ""));
  });
  await page.getByRole("button", { name: "Fight stage 1" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: /^Stage 1: / })).toBeVisible();
  await expect(page.getByText("Hidden until you lock in")).toBeAttached();

  for (let round = 0; round < 2; round++) {
    const pick = page.locator(".hand .pick").first();
    await pick.focus();
    await page.keyboard.press("Enter");
    await expect(pick).toHaveAttribute("aria-pressed", "true");
    await noHorizontalOverflow(page);
    const before = bodies.join("");
    const answer = page.waitForResponse((r) => r.url().includes("/battles/lock"));
    await page.getByRole("button", { name: /^Lock in / }).press("Enter");
    const theirs = (await (await answer).json()).battle.rounds[round].theirs.card_id as string;
    expect(before).not.toContain(theirs);
    await expect(page.locator(".verdict")).toContainText(/take|level/i);
    await noHorizontalOverflow(page);
    await page.getByRole("button", { name: "Next round" }).press("Enter");
    await expect(page.locator(".hand > li")).toHaveCount(4 - round); // used cards leave the hand
  }
  await page.reload();
  await expect(page.locator(".hand > li")).toHaveCount(3);
  await playOut(page);
  await expect(page.locator(".finale-word")).toHaveText(/^(Victory!|Defeat|Draw)$/);
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Back to battles" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Card battles" })).toBeVisible();
});

test("R692 the five can be changed, and a practice match can be given up", async ({ page }) => {
  await ready(page);
  await page.getByRole("button", { name: "Change your five" }).click();
  const boxes = page.getByRole("checkbox");
  await expect(boxes.first()).toBeVisible();
  await page.locator(".picker input:checked").first().uncheck();
  await expect(page.getByRole("button", { name: "Save these five" })).toBeDisabled();
  await page.locator(".picker input:not(:checked):enabled").last().check();
  await page.getByRole("button", { name: "Save these five" }).click();
  await expect(page.getByRole("button", { name: "Change your five" })).toBeVisible();
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Play a practice match" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "You against Practice opponent" })).toBeVisible();
  await page.getByRole("button", { name: "Give up" }).click();
  await page.getByRole("button", { name: "Yes, give up" }).click();
  await expect(page.locator(".finale-word")).toHaveText("Defeat");
});

test("R531 the first twelve stages of the ladder", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "one climb is enough");
  test.setTimeout(240_000);
  await ready(page);
  // a climb needs a hand no Starter pack gives: every card, in the e2e database only
  const player = await page.evaluate(() => localStorage.getItem("nfl-trivia-player")!);
  execFileSync(PY, ["tests/seed_e2e.py", "--give", player], { cwd: backendDir, env: { ...process.env, DATABASE_URL: e2eDatabaseUrl() } });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.reload();
  await page.getByRole("button", { name: "Fight stage 1" }).click();
  let cleared = 0;
  // even a strong hand loses now and then; a defeat costs nothing, so fight again
  for (let tries = 0; tries < 40 && cleared < 12; tries++) {
    await playOut(page);
    const next = page.getByRole("button", { name: "Next stage" });
    const won = await next.isVisible();
    if (won && ++cleared === 12) break;
    await (won ? next : page.getByRole("button", { name: "Fight again" })).click();
    await expect(page.getByRole("region", { name: "Result" })).toBeHidden();
  }
  expect(cleared).toBe(12);
});

test("R1021 R1022 R1024 R1025 a battle built from Generate my best lineup, with pictures and five stats", async ({ page }) => {
  await ready(page);
  await expect(page.getByText(/empty slots?\. You can still battle/)).toBeVisible();
  await page.getByRole("button", { name: "Generate my best lineup" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Your best cards are in." })).toBeVisible();
  await expect(page.locator(".lineup-board .face").first()).toBeVisible();
  await expect(page.locator(".team-overall b")).not.toHaveText("0");
  const hand = page.getByRole("region", { name: "Your five" });
  await expect(hand.getByRole("listitem")).toHaveCount(5);
  await expect(hand.getByRole("listitem").first()).toContainText(/STR.*SPD.*SKL.*DEF.*CLT/s);
  await page.getByRole("button", { name: "Pick my best five" }).click();
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Play a practice match" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "You against Practice opponent" })).toBeVisible();
});
