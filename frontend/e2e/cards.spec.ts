import axeCore from "axe-core";
import { answer, expect, startWho, test } from "./helpers";

test("R323 R324 naming a player earns no card; the reward shows the way to a pack", async ({ page }) => {
  const target = await startWho(page);
  await page.waitForTimeout(1100); // faster than a person can read earns nothing
  await answer(page, target.display_name);
  const reward = page.getByTestId("reward");
  await expect(reward.getByText(/coins to a Standard pack/)).toBeVisible();
  await expect(reward.getByRole("article")).toHaveCount(0);
  await page.goto("/cards");
  await expect(page).toHaveURL(/\/collection$/); // nothing earned before packs
  await expect(page.getByRole("heading", { name: /^Collection:/ })).toBeVisible();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(600); // entry animations
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});

test("R323 the Starter pack waits in the hub and on the Packs page until it is opened", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Open your first pack!" }).click();
  await page.getByRole("button", { name: "Open your Starter pack" }).click();
  await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Open your Starter pack" })).toHaveCount(0);
});
