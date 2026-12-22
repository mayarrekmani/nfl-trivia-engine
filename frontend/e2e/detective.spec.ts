import type { Page } from "@playwright/test";
import { answer, answerBox, expect, noHorizontalOverflow, roundOver, test } from "./helpers";

const clues = (page: Page) => page.locator(".clues > li");

async function start(page: Page) {
  await page.goto("/detective");
  await page.getByLabel("Difficulty").selectOption("medium");
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(answerBox(page)).toBeVisible();
}

test("R47, R314 clues arrive one at a time, the photo comes last, a spent button says why", async ({ page, net }) => {
  await start(page);
  await expect(clues(page)).toHaveCount(1);
  const next = page.getByRole("button", { name: "Next clue" });
  for (let n = 2; n <= 6; n++) {
    await expect(page.getByRole("img", { name: /mystery player/ })).toHaveCount(0);
    await next.click();
    await expect(clues(page)).toHaveCount(n);
  }
  await expect(next).toBeDisabled();
  await expect(page.getByRole("img", { name: "Photo of the mystery player" })).toBeVisible();
  await noHorizontalOverflow(page);
  const early = (await net.bodies()).filter((b) => b.url.includes("/detective/"));
  expect(await page.getByRole("img", { name: "Photo of the mystery player" }).evaluate((el) => getComputedStyle(el).filter)).toBe("none");
  for (const b of early) expect(b.body).not.toContain("player_id");
  await expect(page.getByText("That was the last clue.")).toBeVisible();
});

test("R47 guess, give up and play the next round", async ({ page }) => {
  await start(page);
  await answer(page, "Nobody Real");
  await expect(page.getByText("No player by that name").first()).toBeVisible();
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeVisible();
  await page.getByRole("button", { name: "Next round" }).click();
  await expect(answerBox(page)).toBeVisible();
  await expect(clues(page)).toHaveCount(1);
});
