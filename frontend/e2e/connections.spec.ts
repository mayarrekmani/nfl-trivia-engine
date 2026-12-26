import axeCore from "axe-core";
import { expect, test } from "./helpers";

test("R118 four players, one guess, the link revealed, Enter for the next", async ({ page }) => {
  await page.goto("/connections");
  await page.getByRole("button", { name: "Start round" }).click();
  const choices = page.getByRole("group", { name: "What connects them" }).getByRole("button");
  await expect(choices).toHaveCount(4);
  await expect(page.locator(".faces li")).toHaveCount(4);
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400); // entry animations fade in
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await choices.first().click();
  await expect(page.getByText("The connection:")).toBeVisible();
  await expect(choices).toHaveCount(0);
  await expect(page.locator("[data-next]")).toBeEnabled(); // Enter does nothing until then
  await page.keyboard.press("Enter");
  await expect(choices).toHaveCount(4);
});
