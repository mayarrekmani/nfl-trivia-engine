import type { Page } from "@playwright/test";
import { expect, league, noHorizontalOverflow, test } from "./helpers";

const box = (page: Page, slot: string) => page.getByRole("combobox", { name: `Player for ${slot}` });

async function start(page: Page, rule = "All-time") {
  await page.goto("/dreamteam");
  await page.getByRole("button", { name: "Classic" }).click();
  await page.getByLabel("Rule").selectOption({ label: rule });
  await page.getByRole("button", { name: "Start building" }).click();
  await expect(box(page, "QB")).toBeVisible();
}

test("R50 a wrong position is explained and a pick fills its slot", async ({ page }, info) => {
  await start(page);
  const of = (g: string) => league().players.filter((p) => p.position_group === g).map((p) => p.display_name);
  const uniq = (g: string) => of(g).find((n) => league().players.filter((p) => p.display_name === n).length === 1)!;
  await box(page, "QB").fill(uniq("TE"));
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(page.getByText("QB needs a quarterback.")).toBeVisible();
  await box(page, "QB").fill(uniq("QB"));
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(page.getByText(`added at QB.`)).toBeVisible();
  await expect(box(page, "WR1")).toBeVisible();
  await noHorizontalOverflow(page);
  await page.screenshot({ path: `test-results/dreamteam-${info.project.name}.png`, fullPage: true });
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: /of the best lineup/ })).toBeFocused();
  await expect(page.getByRole("table", { name: "Best possible lineup" })).toBeVisible();
});

test("R51 a random team is shown with its wheel", async ({ page }) => {
  await start(page, "Random team");
  await expect(page.getByRole("heading", { name: /^Played for the / })).toBeVisible();
});
