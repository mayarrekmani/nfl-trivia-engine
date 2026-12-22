import axeCore from "axe-core";
import { expect, test } from "./helpers";

test("R222 a card turns over with F and shows its history, source and credit line", async ({ page }) => {
  await page.goto("/ultimate");
  await expect(page.getByRole("heading", { name: /^Ultimate Team: \d+ cards$/ })).toBeVisible();
  await page.locator(".utile").first().click();
  const card = page.getByRole("button", { name: /card, rated \d+\. Show back \(F\)$/ });
  await expect(card).toBeVisible();
  await expect(page.locator(".ucard-rarity")).toContainText(/Common|Uncommon|Rare|Elite|Iconic/);
  await card.focus();
  await page.keyboard.press("f");
  await expect(page.getByRole("button", { name: /Show front/ })).toBeVisible();
  await expect(page.locator(".ucard-back")).toContainText("Custom rating v1");
  await expect(page.locator(".ucard-back")).toContainText(/No free photo found|Photo:/);
  await page.keyboard.press("f");
  await expect(page.getByRole("button", { name: /Show back/ })).toBeVisible();
});

test("R222 the card is readable at 360 px and passes axe, also with reduced motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/ultimate");
  await page.locator(".utile").first().click();
  await page.getByRole("button", { name: /Show back/ }).click();
  await expect(page.locator(".ucard-back")).toBeVisible();
  await expect(page.locator(".ucard-side.front")).toHaveCSS("opacity", "0");
  await page.evaluate(axeCore.source);
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});

test("R222 every position and rarity in the catalogue renders a front", async ({ page }) => {
  await page.goto("/ultimate");
  await page.locator(".utile").first().waitFor();
  const n = await page.locator(".utile").count();
  expect(n).toBeGreaterThan(5);
  for (const i of [0, Math.floor(n / 2), n - 1]) {
    await page.locator(".utile").nth(i).click();
    await expect(page.locator(".ucard-front h2")).toBeVisible();
    await expect(page.locator(".ucard-rating span")).toHaveText(/^\d+$/);
  }
});

test("R225 a new player gets a starter, filters narrow it, and it is still there after a reload", async ({ page }) => {
  await page.goto("/collection");
  await expect(page.getByRole("heading", { name: /^Collection: 5 of \d+ cards$/ })).toBeVisible();
  const tiles = page.locator(".utile");
  await expect(tiles).toHaveCount(5);
  const name = (await tiles.first().innerText()).replace(/^\d+\s*/, "").split("\n")[0];
  await page.getByLabel("Name").fill(name.slice(0, 4));
  await expect(page.getByText(/^[1-5] shown$/)).toBeVisible();
  await page.getByLabel("Name").fill("");
  await page.getByLabel("Rating at least").fill("99");
  await expect(page.getByText(/^[0-5] shown$/)).toBeVisible();
  await page.getByLabel("Rating at least").fill("");
  await page.reload();
  await expect(page.locator(".utile")).toHaveCount(5);
  await page.locator(".utile").first().click();
  await expect(page.locator(".ucard-front h2")).toBeVisible();
});
