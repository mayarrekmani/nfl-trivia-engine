import { expect, noHorizontalOverflow, test } from "./helpers";

test("R810 the hub has one primary action and the player status on every screen", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/");
  await expect(page.locator("main .btn:not(.ghost)")).toHaveText(["Play"]);
  const status = page.getByRole("region", { name: "Your progress" });
  await expect(status.getByRole("progressbar")).toBeVisible();
  await expect(status.getByRole("link", { name: /coins/ })).toBeVisible();
  await expect(status.getByRole("link", { name: /Daily/ })).toBeVisible();
  await noHorizontalOverflow(page);
  await page.goto("/who");
  await expect(status.getByRole("link", { name: /coins/ })).toBeVisible();
});

test("R810 opening a pack updates the header without a reload", async ({ page }) => {
  await page.goto("/packs");
  const waiting = page.getByRole("region", { name: "Your progress" }).getByRole("link", { name: /pack(s)? waiting/ });
  await expect(waiting).toBeVisible();
  await page.getByRole("button", { name: "Open your Starter pack" }).click();
  await expect(waiting).toHaveCount(0);
});

test("R910 Play goes straight into an Endless run, and a reload or Play again resumes it", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /^(Play|Continue playing)$/ }).click();
  await expect(page).toHaveURL(/\/endless$/);
  await expect(page.getByText("Lives 3 of 3")).toBeVisible(); // no setup screen in between
  const choices = page.getByRole("group", { name: "Choose the player" }).getByRole("button");
  await expect(choices).toHaveCount(4);
  const dealt = await choices.allInnerTexts();
  await page.reload();
  await expect(choices).toHaveText(dealt);
  await page.getByRole("button", { name: "Pass (costs a life)" }).click();
  await expect(page.getByText("Lives 2 of 3")).toBeVisible();
  await page.goto("/");
  await page.getByRole("button", { name: /^(Play|Continue playing)$/ }).click();
  await expect(page.getByText("Lives 2 of 3")).toBeVisible();
  await expect(page.getByText("Question 2")).toBeVisible();
});

test("R916 the hub shows the XP left to the next level and its reward", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /^(Play|Continue playing)$/ }).click();
  await page.getByRole("button", { name: "Pass (costs a life)" }).click();
  await expect(page.getByTestId("reward")).toBeVisible();
  await page.goto("/");
  await expect(page.getByText(/\d+ XP to level 2\. Next reward: \d+ coins/)).toBeVisible();
});

test("R910 a failed resume offers a retry and keeps the run", async ({ page, net }) => {
  await page.goto("/endless?play=1");
  const choices = page.getByRole("group", { name: "Choose the player" }).getByRole("button");
  await expect(choices).toHaveCount(4);
  const dealt = await choices.allInnerTexts();
  await page.route("**/endless/state", (r) => r.abort(), { times: 1 });
  await page.reload();
  await page.getByRole("button", { name: /try again/i }).click();
  await expect(choices).toHaveText(dealt);
  net.errors.length = 0; // the blocked request is the point of the test
});
