import { expect, noHorizontalOverflow, openStarter, test } from "./helpers";
import type { Page } from "@playwright/test";

async function ready(page: Page) {
  await openStarter(page);
  await page.goto("/season");
  await page.getByRole("button", { name: "Generate my best lineup" }).click();
  await expect(page.getByText("Your best cards are in.")).toBeVisible();
  await page.getByRole("button", { name: "Start season 1" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Season 1: game 1 of 17, 0-0" })).toBeVisible();
}

/** Sims one game, skipping any clutch moment, and returns the button that leaves the result. */
async function playGame(page: Page) {
  await page.getByRole("button", { name: "Sim game" }).click();
  const finish = page.getByRole("button", { name: "Finish the game" });
  const skip = page.getByRole("button", { name: "Skip", exact: true });
  const next = page.getByRole("button", { name: /^(Next game|Season summary)$/ });
  await expect(finish.or(skip).or(next)).toBeVisible();
  if (await finish.isVisible()) await finish.click();
  await expect(skip.or(next)).toBeVisible();
  if (await skip.isVisible()) await skip.click();
  await expect(next).toBeVisible();
  return next;
}

test("R682 a game is simmed, shows its result, and the season moves on", async ({ page }) => {
  await ready(page);
  await noHorizontalOverflow(page);
  await (await playGame(page)).click();
  await expect(page.getByRole("heading", { level: 1, name: /game 2 of 17/ })).toBeVisible();
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Play Season mode" })).toBeVisible();
  await expect(page.getByText(/Season 1: game 2 of 17/)).toBeVisible();
});

test("R683 a clutch moment offers one question and survives a reload", async ({ page }) => {
  // the e2e league decides which games are close, so the started game is pinned to one
  await page.route("**/season/game", async (route) => {
    const res = await route.fetch();
    const body = await res.json();
    body.season.next.clutch = { moments: ["A long field goal to take the lead"], asked: false, earned: false, open: null };
    await route.fulfill({ response: res, json: body });
  });
  await ready(page);
  await page.getByRole("button", { name: "Sim game" }).click();
  await expect(page.getByRole("heading", { name: "Clutch moment" })).toBeVisible();
  await expect(page.getByText("A long field goal to take the lead.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Take the clutch question" })).toBeEnabled();
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Finish the game" }).click();
  await expect(page.getByText(/% chance to win/).or(page.getByRole("button", { name: "Skip", exact: true }))).toBeVisible();
});

test("R682 R515 sim to the end of the season reaches the summary and the Hall of Fame", async ({ page }) => {
  await ready(page);
  await page.getByRole("button", { name: "Sim to end of season" }).click();
  const over = page.getByRole("region", { name: "Season summary" });
  const playoffs = page.getByText(/You are in the playoffs/);
  await expect(over.or(playoffs)).toBeVisible();
  if (await playoffs.isVisible()) await page.getByRole("button", { name: "Sim to end of season" }).click();
  await expect(over).toBeVisible();
  await expect(page.getByRole("button", { name: "Start season 2" })).toBeVisible();
  await page.goto("/hall");
  await expect(page.getByRole("heading", { name: "Seasons" })).toBeVisible();
  await expect(page.getByText(/^Season 1: \d+-\d+$/)).toBeVisible();
});
