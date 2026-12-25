import { expect, test } from "./helpers";

test.use({ viewport: { width: 360, height: 740 } });

for (const path of ["/", "/who", "/collection", "/packs", "/season", "/hall", "/dreamteam"]) {
  test(`R251 ${path} does not scroll sideways at 360 px`, async ({ page }) => {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  });
}

test("R251 the answer box of Who's that player starts above the score bar", async ({ page }) => {
  await page.goto("/who");
  await page.getByRole("button", { name: "Start round" }).click();
  const box = page.locator(".a-input input, .a-input button, .choices button, .choices label").first();
  await box.waitFor();
  const bar = await page.locator(".scorebug").boundingBox();
  const at = await box.boundingBox();
  expect(at!.y + at!.height).toBeLessThanOrEqual(bar!.y);
});

test("R251 the spin draft shows the wheel and the answer box on one 360 px screen", async ({ page }) => {
  await page.goto("/dreamteam");
  await page.getByRole("button", { name: "Start the draft" }).click();
  await page.getByRole("button", { name: "Spin the wheel" }).click();
  const box = page.getByLabel("Player for QB");
  await box.waitFor();
  const at = await box.boundingBox();
  expect(at!.y + at!.height).toBeLessThanOrEqual(740 - 58); // above the score bar
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});

test.describe("R320", () => {
  test.use({ level: "easy" });

  test("R320 all four easy choices show above the score bar at 360x740", async ({ page }) => {
    await page.goto("/who");
  await page.getByRole("button", { name: "Start round" }).click();
    const choices = page.getByRole("group", { name: "Choose the player" }).getByRole("button");
    await expect(choices).toHaveCount(4);
    const bar = (await page.locator(".scorebug").boundingBox())!;
    for (const b of await choices.all()) {
      const at = (await b.boundingBox())!;
      expect(at.y + at.height).toBeLessThanOrEqual(bar.y);
    }
    await page.screenshot({ path: "test-results/r320-who-360.png" });
  });
});

test("R320 the Daily answer box is above the fold at 1280x800", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/daily");
  await page.getByRole("button", { name: "Start the run" }).click();
  const box = page.getByRole("combobox", { name: "Your answer" });
  await box.waitFor();
  await page.locator(".headshot img").waitFor();
  const at = (await box.boundingBox())!;
  expect(at.y + at.height).toBeLessThanOrEqual(800);
  await page.screenshot({ path: "test-results/r320-daily-1280.png" });
});
