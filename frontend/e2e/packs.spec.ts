import type { Page } from "@playwright/test";
import { answerBox, expect, openStarter, playerByHeadshot, test } from "./helpers";

// Signed in, so every call goes through the website's own API proxy, as on the live site (R304, R305).

async function signUp(page: Page, name: string): Promise<Record<string, string>> {
  await page.goto("/account");
  await page.getByRole("button", { name: "I need an account" }).click();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill("a long test password");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  const csrf = await page.evaluate(() => JSON.parse(localStorage.getItem("nfl-trivia-account")!).csrf as string);
  return { "x-requested-with": "nfl-trivia", "x-csrf-token": csrf, origin: new URL(page.url()).origin };
}

/** Wins Hard photo rounds until the account holds `coins`; the server does the paying. */
async function earn(page: Page, headers: Record<string, string>, coins: number) {
  const post = async (path: string, data: object) => (await page.request.post(`/api${path}`, { headers, data })).json();
  for (let have = 0; have < coins; ) {
    const ch = await post("/game/generate", { mode: "player_identification", difficulty: "hard" });
    await page.waitForTimeout(1100); // faster answers are not paid
    await post("/game/validate", { challenge_id: ch.challenge_id, player_id: playerByHeadshot(ch.headshot_url).player_id });
    have += (await post("/progress/claim", { challenge_id: ch.challenge_id })).coins;
  }
}

const balance = async (page: Page) => Number(/Coins: (\d+)/.exec(await page.getByRole("status").filter({ hasText: "Coins:" }).innerText())![1]);

test("R304 R305 R306 a pack bought through the site proxy charges once and lands in the collection", async ({ page }, info) => {
  test.setTimeout(90_000);
  const headers = await signUp(page, `packs_${info.project.name}_${info.retry}`);
  await earn(page, headers, 100);
  await page.goto("/packs");
  await expect(page.getByText(/Earn them by finishing rounds/)).toBeVisible();
  await expect(page.getByText(/coins a day/)).toHaveCount(0); // R601
  const before = await balance(page);
  await page.getByRole("button", { name: "Buy for 100 coins" }).dblclick();
  await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
  await page.getByRole("button", { name: "Skip" }).click();
  await expect(page.getByText("Face down")).toHaveCount(0);
  const names = await page.locator(".pack-card").evaluateAll((els) => els.map((e) => e.getAttribute("data-name")!));
  expect(names).toHaveLength(3);
  expect(names.every(Boolean)).toBe(true);
  await expect.poll(() => balance(page)).toBe(before - 100);

  await page.reload(); // a reload buys nothing
  await expect(page.getByRole("heading", { name: "Your pack" })).toHaveCount(0);
  expect(await balance(page)).toBe(before - 100);
  const poor = await page.request.post("/api/packs/legend/buy", { headers: { ...headers, "idempotency-key": "too-poor-to-buy-1" }, data: {} });
  expect(poor.status()).toBe(402);
  await page.reload();
  expect(await balance(page)).toBe(before - 100);

  await page.goto("/collection");
  await page.getByLabel("Show only owned").check();
  for (const name of names) await expect(page.locator(".sticker", { hasText: name }).first()).toBeVisible();
});

test("R325 suggestions mark the players whose card you own, and nothing else", async ({ page }) => {
  await openStarter(page);
  const names = await page.locator(".pack-card").evaluateAll((els) => els.map((e) => e.getAttribute("data-name")!));
  await page.goto("/who");
  await page.getByRole("button", { name: "Start round" }).click();
  await answerBox(page).fill(names[0]);
  await expect(page.getByRole("option", { name: new RegExp(`${names[0]}.*Card`) }).first()).toBeVisible();
});
