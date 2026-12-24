import { expect, noHorizontalOverflow, openStarter, test } from "./helpers";
import type { Page } from "@playwright/test";

async function ready(page: Page) {
  await openStarter(page);
  await page.goto("/season");
  await page.getByRole("button", { name: "Auto-fill my best squad" }).click();
  await expect(page.getByText("Your best cards are in.")).toBeVisible();
  await page.getByRole("button", { name: "Start season 1" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Season 1: game 1 of 17, 0-0" })).toBeVisible();
}

async function playGame(page: Page) {
  await page.getByRole("button", { name: "Start game" }).click();
  await page.getByRole("button", { name: "Kick off" }).click();
  const skip = page.getByRole("button", { name: "Skip" });
  const next = page.getByRole("button", { name: /^(Next game|Season summary)$/ });
  await expect(skip.or(next)).toBeVisible();
  if (await skip.isVisible()) await skip.click();
  await expect(next).toBeVisible();
  return next;
}

test("R515 a game: trivia, reveal, result, and it survives a reload", async ({ page }) => {
  await ready(page);
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Start game" }).click();
  await page.getByRole("button", { name: "Answer a question" }).click();
  const trivia = page.getByRole("region", { name: "Trivia boost question" });
  await expect(trivia).toBeVisible();
  await page.reload(); // mid-game: the same question is still there
  await expect(trivia).toBeVisible();
  await trivia.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByText("No boost this time.")).toBeVisible();
  await page.getByRole("button", { name: "Kick off" }).focus();
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Skip" }).click();
  await expect(page.getByText(/% chance to win/)).toBeVisible();
  await expect(page.getByText(/^(Victory!|Upset!|Defeat)$/)).toBeVisible();
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Next game" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /game 2 of 17/ })).toBeVisible();
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Play Season mode" })).toBeVisible();
  await expect(page.getByText(/Season 1: game 2 of 17/)).toBeVisible();
});

test("R606 keyboard focus follows the screen after Start game", async ({ page }) => {
  await ready(page);
  await page.getByRole("button", { name: "Start game" }).press("Enter");
  await expect(page.getByRole("heading", { level: 2, name: /^Week|against|away at/ })).toBeFocused();
});

test("R515 R516 a full season reaches its summary and the Hall of Fame", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "one full season is enough");
  test.setTimeout(240_000);
  await ready(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (let game = 1; game <= 21; game++) {
    const next = await playGame(page);
    const over = (await next.innerText()) === "Season summary";
    await next.click();
    if (over) break;
  }
  await expect(page.getByRole("button", { name: "Start season 2" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Season summary" })).toBeVisible();
  await page.goto("/hall");
  await expect(page.getByRole("heading", { name: "Seasons" })).toBeVisible();
  await expect(page.getByText(/^Season 1: \d+-\d+$/)).toBeVisible();
});
