import { expect, type Page } from "@playwright/test";
import { test } from "./helpers";
import { API } from "./env";

/** The API answers only after `delay` of the page's own clock. */
async function asleep(page: Page, delay: number) {
  await page.clock.install();
  let up = false;
  const held: (() => void)[] = [];
  await page.route(`${API}/**`, async (route) => {
    if (!up) await new Promise<void>((go) => held.push(go));
    await route.continue().catch(() => {}); // an attempt the page already gave up on
  });
  await page.goto("/");
  const passed = async (ms: number) => {
    for (let t = 0; t < ms; t += 1000) await page.clock.runFor(1000);
    if (ms >= delay) { up = true; held.splice(0).forEach((go) => go()); }
  };
  return { passed, wakeUp: () => { up = true; held.splice(0).forEach((go) => go()); } };
}
const screen = (page: Page) => page.getByRole("dialog", { name: /^Loading/ });

test("R1112 R1114 a 20 s wake: the screen appears, explains itself, then leaves", async ({ page, net }) => {
  const api = await asleep(page, 20_000);
  await expect(screen(page)).toBeHidden();
  await api.passed(2000);
  await expect(screen(page)).toBeVisible();
  await expect(screen(page).getByRole("status")).toHaveText("Loading your game.");
  await api.passed(4000);
  await expect(screen(page).getByRole("status")).toContainText("Waking up the server");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await api.passed(14_000);
  api.wakeUp();
  await page.clock.runFor(2000);
  await expect(screen(page)).toBeHidden();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  net.errors.length = 0;
});

test("R1113 100 s without an answer offers Try again, which works", async ({ page, net }) => {
  const api = await asleep(page, 1_000_000);
  await api.passed(120_000);
  await expect(screen(page).getByRole("alert")).toContainText("could not reach the game server");
  await screen(page).getByRole("button", { name: "Try again" }).click();
  await expect(screen(page).getByRole("status")).toBeVisible(); // waiting again, in words
  api.wakeUp();
  for (let i = 0; i < 40; i++) await page.clock.runFor(1000);
  await expect(screen(page)).toBeHidden();
  net.errors.length = 0;
});

test("R1113 a server that wakes after the limit is noticed without a click", async ({ page, net }) => {
  const api = await asleep(page, 1_000_000);
  await api.passed(120_000);
  await expect(screen(page).getByRole("alert")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await expect(screen(page)).toBeVisible();
  api.wakeUp();
  for (let i = 0; i < 40; i++) await page.clock.runFor(1000);
  await expect(screen(page)).toBeHidden();
  net.errors.length = 0;
});

test("R1113 an API that is down ends in words and a button, never a bare spinner", async ({ page, net }) => {
  await page.clock.install();
  await page.route(`${API}/**`, (route) => route.abort());
  await page.goto("/");
  for (let t = 0; t < 120; t++) await page.clock.runFor(1000);
  await expect(screen(page).getByRole("button", { name: "Try again" })).toBeVisible();
  net.errors.length = 0;
});

test("R1111 R1112 a quick API never shows the screen, and one cookie-free wake-up is sent", async ({ page }) => {
  const pings: Record<string, string>[] = [];
  page.on("request", (r) => { if (r.url() === `${API}/health`) pings.push(r.headers()); });
  await page.addInitScript(() => {
    new MutationObserver(() => { if (document.querySelector(".waking[open]")) (window as unknown as { flashed: boolean }).flashed = true; })
      .observe(document, { childList: true, subtree: true, attributes: true });
  });
  await page.goto("/");
  await page.waitForTimeout(3000);
  expect(await page.evaluate(() => (window as unknown as { flashed?: boolean }).flashed ?? false)).toBe(false);
  expect(pings).toHaveLength(1);
  expect(pings[0].cookie).toBeUndefined();
});

test("R1114 reduced motion keeps the football still", async ({ page, net }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const api = await asleep(page, 1_000_000);
  await api.passed(3000);
  await expect(screen(page)).toBeVisible();
  expect(await page.locator(".waking-ball").evaluate((e) => getComputedStyle(e).animationIterationCount)).toBe("1");
  net.errors.length = 0;
});

test("R1115 the home page does not jump when the real content arrives", async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as unknown as { shift: number };
    w.shift = 0;
    if (!PerformanceObserver.supportedEntryTypes.includes("layout-shift")) return;
    new PerformanceObserver((l) => { for (const e of l.getEntries() as unknown as { value: number; hadRecentInput: boolean }[]) if (!e.hadRecentInput) w.shift += e.value; })
      .observe({ type: "layout-shift", buffered: true });
  });
  await page.route(`${API}/meta`, async (route) => { await new Promise((go) => setTimeout(go, 1000)); await route.continue(); });
  await page.goto("/");
  await page.waitForTimeout(4000);
  const shift = await page.evaluate(() => (window as unknown as { shift: number }).shift);
  console.log(`home layout shift: ${shift.toFixed(3)}`);
  expect(shift).toBeLessThan(0.1);
});
