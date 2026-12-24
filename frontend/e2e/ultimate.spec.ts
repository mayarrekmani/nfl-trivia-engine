import axeCore from "axe-core";
import type { Route } from "@playwright/test";
import { expect, openStarter, test } from "./helpers";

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
  await expect(page.locator(".ucard-back")).toContainText("Custom rating v3");
  await expect(page.locator(".ucard-back")).toContainText(/Photo:|Headshot:|No photo: original drawing/);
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
  await openStarter(page);
  await page.goto("/collection");
  await expect(page.getByRole("heading", { name: /^Collection: 5 of \d+ cards$/ })).toBeVisible();
  await page.getByLabel("Show only owned").check();
  const tiles = page.locator(".sticker");
  await expect(tiles).toHaveCount(5);
  const name = await tiles.first().locator(".slot-name").innerText();
  await page.getByLabel("Name").fill(name.slice(0, 4));
  await expect(page.getByText(/^[1-5] shown$/)).toBeVisible();
  await page.getByLabel("Name").fill("");
  await page.getByLabel("Rating at least").fill("99");
  await expect(page.getByText(/^[0-5] shown$/)).toBeVisible();
  await page.getByLabel("Rating at least").fill("");
  await page.reload();
  await page.getByLabel("Show only owned").check();
  await expect(tiles).toHaveCount(5);
  await tiles.first().click();
  await expect(page.locator(".ucard-front h2")).toBeVisible();
});

const SHOP = {
  coins: 500,
  packs: [{ pack: "standard", title: "Standard", price: 100, size: 3, guarantee: "The first card is Uncommon or better", series: "All series",
    rarities: ["Common", "Uncommon", "Rare", "Elite", "Iconic"], odds: [60, 28, 9, 2.5, 0.5], first_card_odds: [0, 70, 22.5, 6.25, 1.25] }],
};
/** Answers API calls only; the page itself is also at /packs. */
const api = (json: unknown) => (r: Route) => (r.request().resourceType() === "fetch" ? r.fulfill({ json }) : r.fallback());
const CARDS = [1, 2, 3].map((i) => ({ card_id: `c${i}`, player_id: `p${i}`, display_name: `Test Player ${i}`, position: "QB", team: null, series: "Base", season_year: 2023, rating: 80 + i, rarity: "Rare" }));

test("R231 the pack page shows price, guarantee and odds first, and the reveal can be skipped", async ({ page }) => {
  let bought = 0;
  await page.route("**/packs", api(SHOP));
  await page.route("**/packs/standard/buy", (r) => { bought++; return api({ coins: 400, replay: false, cards: CARDS })(r); });
  await page.goto("/packs");
  await expect(page.getByText("100 coins", { exact: false }).first()).toBeVisible();
  await expect(page.getByText("The first card is Uncommon or better")).toBeVisible();
  await expect(page.getByRole("cell", { name: "28%" })).toBeVisible();
  await page.getByRole("button", { name: "Buy for 100 coins" }).click();
  await expect(page.getByText("Face down")).toHaveCount(3);
  await page.getByRole("button", { name: "Turn over next card" }).click();
  await expect(page.getByText("Test Player 1")).toBeVisible();
  await page.getByRole("button", { name: "Skip" }).click();
  await expect(page.getByText("Test Player 3")).toBeVisible();
  await expect(page.getByText(/Coins: 400/)).toBeVisible();
  expect(bought).toBe(1);
});

test("R231 a player without enough coins cannot buy, and reduced motion shows every card at once", async ({ page }) => {
  await page.route("**/packs", api({ ...SHOP, coins: 40 }));
  await page.goto("/packs");
  await expect(page.getByRole("button", { name: "Need 60 more coins" })).toBeDisabled();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.route("**/packs", api(SHOP));
  await page.route("**/packs/standard/buy", api({ coins: 400, replay: false, cards: CARDS }));
  await page.reload();
  await page.getByRole("button", { name: "Buy for 100 coins" }).click();
  await expect(page.getByText("Test Player 3")).toBeVisible();
  await expect(page.getByText("Face down")).toHaveCount(0);
});
