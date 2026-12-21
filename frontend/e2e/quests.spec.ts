import axeCore from "axe-core";
import { expect, test, startWho, answer, type Target } from "./helpers";

test("R115 R116 a first answer earns a trophy with a toast and moves the quests", async ({ page }) => {
  const target: Target = await startWho(page);
  await page.waitForTimeout(1100); // faster than a person can read earns nothing
  await answer(page, target.display_name);
  await expect(page.getByText("Achievement: First down")).toBeVisible();
  await expect(page.locator(".hud-quests")).toContainText("/3");
  await page.goto("/");
  await expect(page.getByRole("region", { name: "Your game" })).toContainText("Latest achievements");
  await page.goto("/profile");
  await expect(page.getByRole("heading", { name: /^Trophy case: [1-9]/ })).toBeVisible();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400); // entry animations fade in
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});
