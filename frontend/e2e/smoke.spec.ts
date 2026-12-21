import { expect, test } from "@playwright/test";

test("home heading is shown and nothing overflows horizontally", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1, name: "NFL Trivia Engine" })).toBeVisible();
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
  await expect(page.locator("ul.modes > li")).toHaveCount(3);
  await expect(page.locator("ul.modes > li")).toHaveCount(10, { timeout: 15_000 });
  await expect(page.getByText("Waking up the game server", { exact: false })).toHaveCount(0);
});

test("R253 the footer says the project is not affiliated", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("footer")).toContainText("Not affiliated with the NFL, its teams, players or EA SPORTS");
});
