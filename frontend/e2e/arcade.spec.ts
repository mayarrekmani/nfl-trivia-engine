import { expect, test } from "@playwright/test";

test("R106 R107 R109 a new player: Play, first reward, then Enter for the next question", async ({ page }) => {
  const t0 = Date.now();
  await page.goto("/");
  await page.getByRole("button", { name: /^(Play|Continue playing)$/ }).click();
  await expect(page).toHaveURL(/\/endless$/);
  await page.getByRole("button", { name: "Pass (costs a life)" }).click();
  const reward = page.getByTestId("reward");
  await expect(reward).toContainText("XP");
  expect(Date.now() - t0).toBeLessThan(15_000);
  await expect(page.getByRole("progressbar", { name: "XP to the next level" }).first()).toBeVisible();
  const next = page.getByRole("button", { name: "Next question" });
  await expect(next).toBeEnabled();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Pass (costs a life)" })).toBeVisible();
  await expect(reward).toHaveCount(0);
});

test("R108 a wrong answer gets a banner, even with sound off", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("nfl-trivia-muted", "1"));
  await page.goto("/who");
  await page.getByLabel("Difficulty").selectOption("medium"); // easy offers choices, not a typed box
  await page.getByRole("button", { name: "Start round" }).click();
  const box = page.getByRole("combobox", { name: "Your answer" });
  await box.fill("Peyton Nobody");
  await expect(page.locator(".hud .wrap")).toBeVisible();
  await box.press("Enter");
  await expect(page.locator(".banner, [role=status]").filter({ hasText: /fumble|no player/i }).first()).toBeVisible();
});

test("R106 the home page shows level, stats and new-mode tags, without sideways scrolling at 360px", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/");
  await expect(page.getByRole("region", { name: "Your game" })).toContainText("Level 1, Rookie");
  await expect(page.getByText("New!")).toHaveCount(0); // to a new player everything is new (PD2)
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});
