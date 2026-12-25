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
