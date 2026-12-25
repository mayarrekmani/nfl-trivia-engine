import { answer, expect, noHorizontalOverflow, startWho, test } from "./helpers";

test("R840 R841 the hub shows today's goals and records, and a round moves them", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/");
  const today = page.getByRole("region", { name: "Today's goals" });
  await expect(today.getByRole("listitem")).toHaveCount(3);
  await expect(today.getByText("Best Ultimate Run")).toBeVisible();
  await noHorizontalOverflow(page);

  const t = await startWho(page);
  await page.waitForTimeout(1100);
  await answer(page, t.display_name);
  await expect(page.getByTestId("reward")).toContainText(/Collection: 0 of \d+ cards\./);
  await page.goto("/");
  await expect(today).toContainText("Day streak: 1. Today counts.");
});

test("R842 the Ultimate Run card says the rules, the state and the prize", async ({ page }) => {
  await page.goto("/daily");
  await expect(page.getByText("Not played yet today.")).toBeVisible();
  await expect(page.getByText("settled after midnight New York time", { exact: false })).toBeVisible();
});
