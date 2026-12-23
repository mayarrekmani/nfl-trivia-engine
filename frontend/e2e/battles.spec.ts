import { expect, noHorizontalOverflow, openStarter, test } from "./helpers";
import { execFileSync } from "node:child_process";
import type { Page } from "@playwright/test";
import { PY, backendDir, e2eDatabaseUrl } from "./env";

async function ready(page: Page) {
  await openStarter(page);
  await page.goto("/battles");
  await page.getByRole("button", { name: "Auto-fill my best squad" }).click();
  await expect(page.getByText("Your best cards are in.")).toBeVisible();
}

async function revealAll(page: Page) {
  for (let i = 0; i < 8; i++) {
    await page.getByRole("button", { name: /^Reveal / }).click();
    await expect(page.locator(".ticker")).toContainText(i < 7 ? `${i + 1} of 8` : "Final");
  }
}

test("R523 a battle: trivia, matchup by matchup, result, and it survives a reload", async ({ page }) => {
  await ready(page);
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Fight stage 1" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: /^Stage 1: / })).toBeVisible();
  await page.getByRole("button", { name: "Reveal QB" }).click();
  await expect(page.locator(".ticker")).toContainText("1 of 8");
  await page.reload();
  await expect(page.locator(".ticker")).toContainText("1 of 8");
  await page.getByRole("button", { name: "Answer a question for a boost" }).click();
  await page.getByRole("region", { name: "Trivia boost question" }).getByRole("button", { name: "Give up" }).click();
  await expect(page.getByText("No boost this time.")).toBeVisible();
  for (let i = 1; i < 8; i++) {
    await page.getByRole("button", { name: /^Reveal / }).click();
    await expect(page.locator(".ticker")).toContainText(i < 7 ? `${i + 1} of 8` : "Final");
  }
  await expect(page.getByText(/^(Victory!|Defeat)$/)).toBeVisible();
  await noHorizontalOverflow(page);
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Play Card battles" })).toBeVisible();
  await expect(page.getByText(/Stage [12] of 30/)).toBeVisible();
});

test("R531 the first twelve stages of the ladder", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "one climb is enough");
  test.setTimeout(240_000);
  await ready(page);
  // a climb needs a squad no Starter pack gives: every card, in the e2e database only
  const player = await page.evaluate(() => localStorage.getItem("nfl-trivia-player")!);
  execFileSync(PY, ["tests/seed_e2e.py", "--give", player], { cwd: backendDir, env: { ...process.env, DATABASE_URL: e2eDatabaseUrl() } });
  await page.reload();
  await page.getByRole("button", { name: "Auto-fill my best squad" }).click();
  await expect(page.getByText("Your best cards are in.")).toBeVisible();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.getByRole("button", { name: "Fight stage 1" }).click();
  let cleared = 0;
  // even a strong squad loses now and then; a defeat costs nothing, so fight again
  for (let tries = 0; tries < 40 && cleared < 12; tries++) {
    await revealAll(page);
    const next = page.getByRole("button", { name: "Next stage" });
    const again = page.getByRole("button", { name: "Fight again" });
    await expect(next.or(again)).toBeVisible();
    if (await next.isVisible()) { cleared++; if (cleared < 12) await next.click(); }
    else await again.click();
    await expect(page.getByRole("button", { name: /^Reveal / }).or(next)).toBeVisible();
  }
  expect(cleared).toBe(12);
});
