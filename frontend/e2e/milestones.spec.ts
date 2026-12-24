import axeCore from "axe-core";
import { expect, roundOver, test } from "./helpers";

test("R621 old Milestones links open Roulette, and Home no longer lists Milestones", async ({ page }) => {
  await page.goto("/milestones");
  await expect(page).toHaveURL(/\/roulette$/);
  await page.goto("/");
  await expect(page.getByRole("link", { name: /Statistical Roulette/ }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: /Milestones/ })).toHaveCount(0);
});

test("R621 a milestone round in Roulette reads as one, and Enter goes on", async ({ page }) => {
  // the e2e server never rolls one (backend tests cover the mix), so the first answer is relabelled
  await page.route("**/game/generate", async (route) => {
    const res = await route.fetch();
    const body = await res.json();
    await route.fulfill({ response: res, json: { ...body, mode: "milestone", scope: "season", season: null, season_range: null, team: null } });
    await page.unroute("**/game/generate");
  });
  await page.goto("/roulette");
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(page.getByText("Single season, any one season")).toBeVisible();
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeFocused();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400); // entry animations fade in
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.locator("h1").click();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Give up" })).toBeVisible();
});
