import axeCore from "axe-core";
import { answer, expect, openStarter, startWho, test } from "./helpers";

test("R120 R307 the Hall of Fame shows records, the same cards as Collection and the leaderboards", async ({ page }) => {
  await openStarter(page);
  await page.goto("/collection");
  await page.getByLabel("Show only owned").check(); // best first
  const best = page.locator(".sticker").first();
  const bestName = `${await best.locator(".slot-rating").innerText()} ${await best.locator(".slot-name").innerText()}`;
  const target = await startWho(page);
  await page.waitForTimeout(1100); // faster than a person can read earns nothing
  await answer(page, target.display_name);
  await expect(page.getByTestId("reward")).toBeVisible();
  await page.goto("/hall");
  await expect(page.getByRole("row", { name: /Who's That Player 1 1 / })).toBeVisible();
  await expect(page.getByRole("region", { name: "Rarest cards" })).toContainText(bestName);
  await expect(page.getByRole("heading", { name: "Leaderboards" })).toBeVisible();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(600); // entry animations
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});

test("R673 History is a tab of the Hall of Fame and its old address still works", async ({ page }) => {
  await page.goto("/history");
  await expect(page).toHaveURL(/\/hall\?tab=history$/);
  const history = page.getByRole("tab", { name: "History" });
  await expect(history).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("heading", { name: "Leaderboard" })).toBeVisible();
  await history.focus();
  await page.keyboard.press("ArrowLeft");
  await expect(page.getByRole("tab", { name: "Records" })).toBeFocused();
  await expect(page.getByRole("heading", { name: "Your records" })).toBeVisible();
});
