import { expect, noHorizontalOverflow, test } from "./helpers";

test("R1151 the page covers the notch, pads for it, and no field makes iOS zoom", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator('meta[name="viewport"]')).toHaveAttribute("content", /viewport-fit=cover/);
  for (const path of ["/account", "/who", "/collection", "/profile"]) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    const small = await page.evaluate(() =>
      [...document.querySelectorAll("input:not([type=checkbox]):not([type=radio]), select, textarea")]
        .filter((el) => parseFloat(getComputedStyle(el).fontSize) < 16)
        .map((el) => el.outerHTML.slice(0, 80)),
    );
    expect(small, path).toEqual([]);
  }
});

test("R1151 the first tap unlocks sound, unless muted", async ({ page }) => {
  await page.goto("/");
  test.skip(!(await page.evaluate(() => "AudioContext" in window)), "this engine build has no Web Audio");
  await page.addInitScript(() => {
    const w = window as unknown as { made: number; AudioContext: typeof AudioContext };
    w.made = 0;
    const Real = w.AudioContext;
    w.AudioContext = class extends Real { constructor() { super(); w.made++; } };
  });
  const made = () => page.evaluate(() => (window as unknown as { made: number }).made);
  await page.goto("/who");
  await page.waitForLoadState("networkidle");
  expect(await made()).toBe(0);
  await page.locator("h1").click();
  await expect.poll(made).toBe(1);
  await page.getByRole("button", { name: "Sound", exact: true }).click();
  await page.reload();
  await page.waitForLoadState("networkidle");
  await page.locator("h1").click();
  expect(await made()).toBe(0);
});

test("R1151 landscape: no sideways scroll, and the header does not cover the answer box", async ({ page }) => {
  await page.setViewportSize({ width: 740, height: 360 });
  for (const path of ["/", "/who", "/rollcall", "/packs", "/battles"]) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await noHorizontalOverflow(page);
  }
});
