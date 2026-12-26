import { expect, test, type Page } from "@playwright/test";
import axeCore from "axe-core";

async function violations(page: Page) {
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400); // entry animations fade in
  return page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`));
}

test("R111 R112 a spin draft: spin, re-spin, give up, grade and Enter to play again", async ({ page }) => {
  await page.goto("/dreamteam");
  await page.getByRole("button", { name: "Start the draft" }).click();
  await page.getByRole("button", { name: "Spin the wheel" }).click();
  await expect(page.getByRole("heading", { name: /^Pick 1: Played for/ })).toBeVisible();
  await page.getByRole("button", { name: "Re-spin (2 left)" }).click();
  await expect(page.getByRole("button", { name: "Re-spin (1 left)" })).toBeEnabled();
  await expect(page.getByRole("group", { name: "Lineup board: 0 of 8 filled" })).toBeVisible();
  expect(await violations(page)).toEqual([]);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: /^Grade F: 0% of the best lineup/ })).toBeFocused();
  expect(await violations(page)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Start the draft" })).toBeVisible();
});

test("R650 R651 a field circle chooses its slot, and a picked player shows a picture and a card", async ({ page }) => {
  await page.goto("/dreamteam");
  await page.getByRole("button", { name: "Classic" }).click();
  await page.getByRole("button", { name: "Start building" }).click();
  await page.getByRole("button", { name: "TE: empty, choose" }).click();
  const box = page.getByRole("combobox", { name: "Player for TE" });
  await expect(box).toBeFocused();
  // any eligible tight end: the suggestions hold only players who fit
  for (const letters of ["and", "mar", "jor", "car", "ell", "son"]) {
    const found = page.waitForResponse((r) => r.url().includes("/dreamteam/search"));
    await box.fill(letters);
    if (((await (await found).json()) as unknown[]).length) break;
  }
  await page.getByRole("option").first().click();
  const spot = page.getByRole("button", { name: /^TE: .+, show card$/ });
  await expect(spot.locator(".face")).toBeVisible();
  await expect(page.locator("label.slot .face")).toBeVisible();
  await spot.click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  expect(await violations(page)).toEqual([]);
  await dialog.locator(".ucard, h2").first().click({ position: { x: 4, y: 4 }, force: true });
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  const sent: string[] = [];
  page.on("request", (r) => { if (r.url().endsWith("/dreamteam/finish")) sent.push(r.url()); });
  await page.keyboard.press("Enter"); // Enter must not act on the page behind the card
  await page.waitForTimeout(300);
  expect(sent).toEqual([]);
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});

test("R652 a double spin turns a position wheel and a rule wheel", async ({ page }) => {
  await page.goto("/dreamteam");
  await page.getByRole("checkbox", { name: /^Double spin/ }).check();
  await page.getByRole("button", { name: "Start the draft" }).click();
  const made = page.waitForResponse((r) => r.url().includes("/dreamteam/spin/start"));
  await page.getByRole("button", { name: "Spin both wheels" }).click();
  await made;
  // R1031: both turn in the same window, the position wheel a moment longer
  const turning = page.locator(".wheels .prize.spinning .turn");
  await expect(turning).toHaveCount(2);
  const [slotMs, ruleMs] = await turning.evaluateAll((e) => e.map((g) => parseFloat(getComputedStyle(g).transitionDuration) * 1000));
  expect(slotMs - ruleMs).toBeGreaterThan(0);
  expect(slotMs - ruleMs).toBeLessThanOrEqual(400);
  await expect(page.getByRole("heading", { name: /^Pick 1: (QB|WR1|WR2|RB1|RB2|FLEX|TE|DEF), / })).toBeVisible();
  await expect(page.locator("fieldset.slots input:enabled")).toHaveCount(1);
  await expect(page.locator(".pair-banner")).toContainText(" + ");
  // R1033: a reload keeps the same pair
  const pair = await page.locator(".pair-banner").innerText();
  await page.reload();
  await page.getByRole("button", { name: "Spin both wheels" }).click();
  await expect(page.locator(".pair-banner")).toHaveText(pair);
  expect(await violations(page)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: /^Grade F/ })).toBeVisible();
});

test("R1034 with reduced motion the pair shows at once", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/dreamteam");
  await page.getByRole("checkbox", { name: /^Double spin/ }).check();
  await page.getByRole("button", { name: "Start the draft" }).click();
  await page.getByRole("button", { name: "Spin both wheels" }).click();
  await expect(page.locator(".pair-banner")).toContainText(" + ", { timeout: 500 });
  // a re-spin starts both by itself and lands a new pair
  await page.getByRole("button", { name: "Re-spin (2 left)" }).click();
  await expect(page.locator(".wheels .prize.landed")).toHaveCount(2);
  await expect(page.getByRole("button", { name: "Spin both wheels" })).toHaveCount(0);
});
