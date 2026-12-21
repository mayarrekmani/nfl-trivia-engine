import axeCore from "axe-core";
import { answer, expect, startWho, test } from "./helpers";

test("R117 naming a player turns over a card that lands in the collection", async ({ page }) => {
  const target = await startWho(page);
  await page.waitForTimeout(1100); // faster than a person can read earns nothing
  await answer(page, target.display_name);
  await expect(page.getByTestId("reward").getByRole("article", { name: new RegExp(`^${target.display_name}, `) })).toBeVisible();
  await page.getByRole("link", { name: "Open your collection" }).click();
  await expect(page.getByRole("heading", { name: "Cards: 1" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Recently earned" })).toContainText(target.display_name);
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(600); // entry animations
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});
