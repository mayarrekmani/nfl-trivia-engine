import { expect, test } from "./helpers";

test("R811 tokens exist and the shared buttons are big enough to tap", async ({ page }) => {
  await page.goto("/");
  const missing = await page.evaluate(() => ["--accent", "--ok", "--bad", "--s-4", "--r-3", "--shadow-2", "--dur-fast", "--t-h2"]
    .filter((t) => !getComputedStyle(document.documentElement).getPropertyValue(t).trim()));
  expect(missing).toEqual([]);
  for (const path of ["/", "/who", "/packs", "/season", "/battles"]) {
    await page.goto(path);
    await expect(page.locator("main .btn").first()).toBeVisible();
    for (const b of await page.locator("main .btn:visible").all()) expect((await b.boundingBox())!.height, path).toBeGreaterThanOrEqual(44);
  }
});
