import { expect, noHorizontalOverflow, roundOver, test } from "./helpers";

test.use({ level: null }); // a new player has whatever the server says

test("R860 a new player plays one Easy round, gets the reward, opens the Starter pack and finds the next goal", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Start here:")).toBeVisible();
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Play", exact: true }).click();
  const group = page.getByRole("group", { name: "Choose the player" });
  await expect(group.getByRole("button")).toHaveCount(4);
  await page.waitForTimeout(1200); // an answer faster than a person can read pays no XP
  for (let i = 0; i < 3 && !(await roundOver(page).count()); i++) {
    await group.getByRole("button").nth(i).click();
    // while the server judges, all four are disabled; after a miss, only the ones tried
    await expect.poll(async () => (await roundOver(page).count()) > 0 || (await group.locator("button:disabled").count()) === i + 1).toBeTruthy();
  }
  await expect(page.getByText("Your first reward:")).toBeVisible();
  await noHorizontalOverflow(page);
  await page.getByRole("link", { name: "Back to the hub for your next goal" }).click();
  await expect(page.getByText("Next goal:")).toBeVisible();
  await page.getByRole("link", { name: "Open your first pack!" }).click();
  await page.getByRole("button", { name: "Open your Starter pack" }).click();
  await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
  await page.getByRole("button", { name: "Skip" }).click();
  await page.getByRole("link", { name: "go to the hub for your next goal" }).click();
  await expect(page.getByRole("button", { name: "Continue playing" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Today's goals" })).toBeVisible();
});
