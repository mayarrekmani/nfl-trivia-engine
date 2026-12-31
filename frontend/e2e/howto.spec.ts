import { expect, noHorizontalOverflow, test } from "./helpers";

test.use({ storageState: { cookies: [], origins: [] } });

test("R612 a first visit walks through the game once, by keyboard, and can be reopened", async ({ page }) => {
  await page.goto("/");
  const tour = page.getByRole("dialog");
  await expect(tour.getByRole("heading", { name: "Welcome to 4th & Knowledge" })).toBeVisible();
  await noHorizontalOverflow(page);
  await page.keyboard.press("Enter"); // Next has the focus
  await expect(tour.getByText("Card 2 of 7")).toBeAttached();
  await page.keyboard.press("ArrowLeft");
  await expect(tour.getByText("Card 1 of 7")).toBeAttached();
  await tour.getByRole("button", { name: "Skip" }).click();
  await expect(tour).toBeHidden();
  await page.reload();
  await expect(page.getByRole("heading", { level: 1, name: "4th & Knowledge" })).toBeVisible();
  await expect(tour).toBeHidden();
  await page.getByRole("button", { name: "How to play" }).click();
  for (let i = 0; i < 6; i++) await tour.getByRole("button", { name: "Next" }).click();
  await tour.getByRole("button", { name: "Let's play" }).click();
  await expect(tour).toBeHidden();
});

test("R611 home groups large buttons into Play, Collect and Compete", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("dialog").getByRole("button", { name: "Skip" }).click();
  for (const name of ["Play", "Collect", "Compete"]) await expect(page.getByRole("region", { name })).toBeVisible();
  for (const tile of await page.locator("a.tile").all()) expect((await tile.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  await noHorizontalOverflow(page);
});
