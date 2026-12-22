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
  await expect(page.getByRole("img", { name: "Lineup board: 0 of 8 filled" })).toBeVisible();
  expect(await violations(page)).toEqual([]);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: /^Grade F: 0% of the best lineup/ })).toBeFocused();
  expect(await violations(page)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Start the draft" })).toBeVisible();
});
