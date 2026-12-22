import type { Page } from "@playwright/test";
import { answerBox, expect, metaLoaded, noHorizontalOverflow, test } from "./helpers";

type Counts = { notes: number; buzz: number };

/** Counts the oscillators started and the vibrations asked for. */
async function spy(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { counts: Counts };
    w.counts = { notes: 0, buzz: 0 };
    const start = OscillatorNode.prototype.start;
    OscillatorNode.prototype.start = function (when?: number) { w.counts.notes++; start.call(this, when); };
    Object.defineProperty(navigator, "vibrate", { value: () => { w.counts.buzz++; return true; }, configurable: true });
  });
}
const counts = (page: Page) => page.evaluate(() => (window as unknown as { counts: Counts }).counts);

async function wrongGuess(page: Page) {
  await page.goto("/who");
  await metaLoaded(page);
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(answerBox(page)).toBeVisible();
  await page.getByRole("button", { name: "Give up" }).click();
}

test("R61 sounds play by default, and mute is remembered", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await spy(page);
  await wrongGuess(page);
  await expect.poll(async () => (await counts(page)).notes).toBeGreaterThan(0);
  expect((await counts(page)).buzz).toBeGreaterThan(0);
  const toggle = page.getByRole("button", { name: "Sound", exact: true });
  await expect(toggle).toHaveAttribute("aria-pressed", "true");
  await toggle.click();
  await page.reload();
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await wrongGuess(page);
  await expect(page.getByRole("heading", { name: "Round over" })).toBeVisible();
  expect(await counts(page)).toEqual({ notes: 0, buzz: 0 });
  await noHorizontalOverflow(page);
});

test("R61 reduced motion stops vibration", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await spy(page);
  await wrongGuess(page);
  await expect(page.getByRole("heading", { name: "Round over" })).toBeVisible();
  expect((await counts(page)).buzz).toBe(0);
});
