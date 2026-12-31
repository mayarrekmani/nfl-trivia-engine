import { expect, test } from "@playwright/test";

test("home heading is shown and nothing overflows horizontally", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1, name: "4th & Knowledge" })).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
});

test("all modes appear without a reload when the server is still waking up", async ({ page }) => {
  let calls = 0;
  await page.route("**/meta", (r) => (++calls === 1 ? r.abort("connectionrefused") : r.continue()));
  await page.goto("/");
  await expect(page.getByText("Waking up the game server", { exact: false })).toBeVisible();
  await expect(page.locator(".go-play ul.tiles > li")).toHaveCount(2);
  await expect(page.locator(".go-play ul.tiles > li")).toHaveCount(7, { timeout: 15_000 });
  await expect(page.getByText("Waking up the game server", { exact: false })).toHaveCount(0);
});

test("R253 the footer says the project is not affiliated", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("footer")).toContainText("Not affiliated with or endorsed by the NFL or any team");
});

test("R329 NFL Roulette is gone and its old address goes home", async ({ page }) => {
  await page.goto("/wheels");
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "4th & Knowledge" })).toBeVisible();
  await expect(page.getByText("NFL Roulette")).toHaveCount(0);
});
