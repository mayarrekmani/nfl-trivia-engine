import axeCore from "axe-core";
import { expect, test } from "./helpers";

test("R113 an endless run: three passes, summary, Enter for a new run", async ({ page }) => {
  await page.goto("/endless");
  await page.getByRole("button", { name: "Start a run" }).click();
  for (const left of [2, 1, 0]) {
    await page.getByRole("button", { name: "Pass (costs a life)" }).click();
    await expect(page.getByText(`Lives ${left} of 3`)).toBeVisible();
    await expect(page.getByTestId("reward")).toBeVisible();
    await page.getByRole("button", { name: left ? "Next question" : "See your run" }).click();
  }
  await expect(page.getByRole("heading", { name: /^Run over: 0 points/ })).toBeFocused();
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400); // entry animations fade in
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.locator("h1").click();
  await page.keyboard.press("Enter");
  await expect(page.getByText("Lives 3 of 3")).toBeVisible();
});

test("R302 the easy first step shows four choice buttons and no typed box", async ({ page }) => {
  await page.goto("/endless");
  await page.getByRole("button", { name: "Start a run" }).click();
  await expect(page.getByRole("group", { name: "Choose the player" }).getByRole("button")).toHaveCount(4);
  await expect(page.getByRole("combobox")).toHaveCount(0);
});
