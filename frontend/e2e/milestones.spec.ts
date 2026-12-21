import axeCore from "axe-core";
import { expect, roundOver, test } from "./helpers";

test("R119 a milestone round: give up, see who did it, Enter for the next", async ({ page }) => {
  await page.goto("/milestones");
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(page.getByRole("heading", { name: /in a single season/ })).toBeVisible();
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeFocused();
  await expect(page.getByRole("table").first()).toBeVisible();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400); // entry animations fade in
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.locator("h1").click();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Give up" })).toBeVisible();
});
