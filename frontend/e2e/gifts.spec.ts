import { answer, expect, noHorizontalOverflow, startWho, test } from "./helpers";

test.use({ collectGifts: false });

test("R602 reaching a level shows the gift once and the strip names the next one", async ({ page }) => {
  const target = await startWho(page);
  await page.waitForTimeout(1200); // faster answers earn nothing
  await answer(page, target.display_name);
  const gift = page.getByRole("dialog", { name: "Level up!" });
  await expect(gift).toBeVisible();
  await expect(gift.getByText("+35 coins")).toBeVisible();
  await noHorizontalOverflow(page);
  await page.keyboard.press("Enter"); // Collect has the focus
  await expect(gift).toBeHidden();
  await expect(page.getByText(/^Level 3 gift: 40 coins$/)).toBeAttached();
});

test("R942 R943 a reward closed unclaimed waits in the hub, which counts down to the reset", async ({ page }) => {
  const target = await startWho(page);
  await page.waitForTimeout(1200);
  await answer(page, target.display_name);
  const gift = page.getByRole("dialog", { name: "Level up!" });
  await expect(gift).toBeVisible();
  await page.keyboard.press("Escape"); // closed, not collected
  await page.goto("/");
  await expect(page.getByText(/^Resets in \d/)).toBeVisible();
  await page.getByRole("button", { name: "Claim your level reward" }).click();
  await gift.getByRole("button", { name: "Collect" }).click();
  await expect(page.getByRole("button", { name: "Claim your level reward" })).toHaveCount(0);
  await page.reload();
  await expect(page.getByRole("heading", { name: /^Level 2/ })).toBeVisible();
  await expect(page.getByRole("button", { name: "Claim your level reward" })).toHaveCount(0);
});
