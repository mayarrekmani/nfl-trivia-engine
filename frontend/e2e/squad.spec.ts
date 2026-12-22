import { expect, openStarter, test } from "./helpers";

test("R240 a squad is filled from owned cards, saved, and still there after a reload", async ({ page }) => {
  await openStarter(page);
  await page.goto("/squad");
  await expect(page.getByRole("heading", { name: /^Squad: 0 overall$/ })).toBeVisible();
  const selects = page.locator("select");
  await expect(selects).toHaveCount(8);
  let filled = 0;
  for (let i = 0; i < 8; i++) {
    const options = await selects.nth(i).locator("option").count();
    if (options > 1) { await selects.nth(i).selectOption({ index: 1 }); filled++; }
  }
  expect(filled).toBeGreaterThan(0); // the starter cards fit at least one slot
  const live = page.getByRole("heading", { name: /^Squad: [1-9]/ }); // R311: before saving
  await expect(live).toBeVisible();
  const unsaved = await live.innerText();
  await page.getByRole("button", { name: "Save squad" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();
  await expect(page.getByRole("heading", { name: /^Squad: [1-9]/ })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: unsaved })).toBeVisible(); // the saved value is the same
});

test("R241 the squad image downloads", async ({ page }) => {
  await page.goto("/squad");
  await page.locator("select").first().waitFor();
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Download squad image" }).click()]);
  expect(download.suggestedFilename()).toBe("my-squad.png");
});
