import type { Page } from "@playwright/test";
import { expect, roundOver, test } from "./helpers";

/** Layout shifts the player did not cause by clicking or typing. */
const watchShifts = (page: Page) => page.addInitScript(() => {
  const w = window as unknown as { shifted: number };
  w.shifted = 0;
  new PerformanceObserver((list) => {
    for (const e of list.getEntries() as unknown as { value: number; hadRecentInput: boolean }[]) if (!e.hadRecentInput) w.shifted += e.value;
  }).observe({ type: "layout-shift", buffered: true });
});

const prepared = (page: Page) => page.waitForResponse((r) => r.request().method() === "POST" && r.status() === 204 && /\/(game\/generate|detective\/start|connections\/start)$/.test(r.url()));

for (const { path, giveUp } of [
  { path: "/who", giveUp: "Give up" },
  { path: "/roulette", giveUp: "Give up" },
  { path: "/detective", giveUp: "Give up" },
  { path: "/connections", giveUp: "" },
]) {
  test(`R620 ${path}: the next round is ready at the reveal and Enter continues`, async ({ page }) => {
    await watchShifts(page);
    await page.goto(path);
    await page.getByRole("button", { name: "Start round" }).click();
    const ready = prepared(page);
    if (giveUp) await page.getByRole("button", { name: giveUp }).click();
    else await page.getByRole("group", { name: /connect/i }).getByRole("button").first().click();
    await expect(roundOver(page)).toBeVisible();
    await ready;

    const shown = page.waitForResponse((r) => r.request().method() === "POST" && r.status() === 201 && /\/(game\/generate|detective\/start|connections\/start)$/.test(r.url()));
    await page.locator("h1").click();
    await page.evaluate(() => { (window as unknown as { shifted: number }).shifted = 0; }); // only the change of round is measured
    await page.keyboard.press("Enter");
    await shown;
    await expect(roundOver(page)).toBeHidden();
    await expect(page.locator("#challenge-prompt")).toBeVisible();
    await page.waitForTimeout(path === "/roulette" ? 6000 : 1000); // the wheel lands and late content arrives
    expect(await page.evaluate(() => (window as unknown as { shifted: number }).shifted)).toBeLessThan(0.05);
  });
}
