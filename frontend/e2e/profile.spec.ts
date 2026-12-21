import axeCore from "axe-core";
import { expect, test } from "./helpers";

test("R114 dress the mascot; locked parts wait for their level", async ({ page }) => {
  await page.goto("/profile");
  await page.getByLabel("Jersey number").fill("88");
  await page.getByLabel("Nickname").fill("adm1n");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "nickname" })).toBeVisible();
  await page.getByLabel("Nickname").fill("Big_Tuna");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Big_Tuna" })).toBeVisible();
  await expect(page.locator(".hud .avatar")).toContainText("88");
  await expect(page.getByLabel(/\(level 2\)/).first()).toBeDisabled();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400); // entry animations fade in
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});
