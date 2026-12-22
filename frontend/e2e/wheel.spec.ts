// R326, R327: the prize wheel of the spin draft.
import { expect, noHorizontalOverflow, test } from "./helpers";
import type { Page } from "@playwright/test";

const PACKS = ["Teams", "Colleges", "Letters", "Decades", "Names", "Mixed"];
const spinButton = (page: Page) => page.getByRole("button", { name: "Spin the wheel" });

async function open(page: Page, pack: string) {
  await page.goto("/dreamteam");
  await page.getByLabel("Wheel pack").selectOption({ label: pack });
  const sent = page.waitForResponse((r) => r.url().endsWith("/dreamteam/spin/start"));
  await page.getByRole("button", { name: "Start the draft" }).click();
  return (await (await sent).json()) as { constraint: { label: string }; wheel: { wedges: { full: string; label: string }[]; landed: number } };
}

for (const pack of PACKS) {
  test(`R326 R327 ${pack}: the server's wedge is where the wheel stops`, async ({ page }, info) => {
    const got = await open(page, pack);
    const wedges = page.locator(".prize .wedge");
    await expect(wedges).toHaveCount(got.wheel.wedges.length);
    expect(got.wheel.wedges.length).toBeGreaterThanOrEqual(8);
    expect(got.wheel.wedges.length).toBeLessThanOrEqual(12);
    expect(got.wheel.wedges[got.wheel.landed].full).toBe(got.constraint.label);
    await expect(page.getByRole("list", { name: "Wheel categories" }).getByRole("listitem").first()).toBeVisible();
    await expect(page.getByRole("heading", { name: /spin the wheel/ })).toBeVisible(); // no spoiler before the spin
    await expect(page.getByLabel("Player for QB")).toHaveCount(0);
    await noHorizontalOverflow(page);
    await page.screenshot({ path: `test-results/wheel-${pack}-${info.project.name}-ready.png` });
    await expect(spinButton(page)).toBeFocused();
    const at = Date.now();
    await page.keyboard.press("Space");
    await expect(page.getByRole("heading", { name: `Pick 1: ${got.constraint.label}` })).toBeVisible();
    expect(Date.now() - at).toBeLessThan(4000); // the spin itself is 2.3 s
    await expect(page.getByRole("status").filter({ hasText: "The wheel landed on" })).toContainText(got.constraint.label);
    await expect(page.locator(".prize .wedge.lit")).toHaveCount(1);
    await expect(page.getByLabel("Player for QB")).toBeVisible();
    await noHorizontalOverflow(page);
    await page.screenshot({ path: `test-results/wheel-${pack}-${info.project.name}-landed.png` });
  });
}

test("R327 reduced motion: a highlight sweep, no rotation; Enter spins; a re-spin turns by itself", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await open(page, "Teams");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: /^Pick 1: Played for/ })).toBeVisible();
  expect(await page.locator(".prize .turn").evaluate((el) => (el as SVGGElement).style.transform)).toBe("rotate(0deg)");
  await page.getByRole("button", { name: "Re-spin (2 left)" }).click();
  await expect(page.getByRole("button", { name: "Re-spin (1 left)" })).toBeEnabled();
});

test("R326 a surprise round spins the wheel to the bonus the server chose", async ({ page }) => {
  await page.route(/\/game\/generate$/, async (route) => {
    const res = await route.fetch();
    await route.fulfill({ response: res, json: { ...(await res.json()), surprise: "lightning" } });
  });
  await page.goto("/who");
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(page.getByRole("status").filter({ hasText: "The wheel landed on" })).toContainText("Lightning round", { timeout: 6000 });
  await noHorizontalOverflow(page);
});
