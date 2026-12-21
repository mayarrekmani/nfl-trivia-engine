import axeCore from "axe-core";
import { answer, expect, startWho, test } from "./helpers";

test("R120 the Hall of Fame shows records, rarest cards and the leaderboards", async ({ page }) => {
  const target = await startWho(page);
  await page.waitForTimeout(1100); // faster than a person can read earns nothing
  await answer(page, target.display_name);
  await expect(page.getByTestId("reward")).toBeVisible();
  await page.goto("/hall");
  await expect(page.getByRole("row", { name: /Who's That Player 1 1 / })).toBeVisible();
  await expect(page.getByRole("region", { name: "Rarest cards" })).toContainText(target.display_name);
  await expect(page.getByRole("heading", { name: "Leaderboards" })).toBeVisible();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(600); // entry animations
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});
