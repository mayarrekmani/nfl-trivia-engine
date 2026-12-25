import { expect, openStarter, test } from "./helpers";

test("R850 a battle says why each round went and recaps the match", async ({ page }) => {
  await openStarter(page);
  await page.goto("/battles");
  await page.getByRole("button", { name: "Fight stage 1" }).click();
  for (let i = 0; i < 5; i++) {
    await page.locator(".hand .pick").first().click();
    await page.getByRole("button", { name: /^Lock in/ }).click();
    await expect(page.locator(".why")).toContainText(/decided it: \d+ against \d+|was called and both had/);
    await page.getByRole("button", { name: /Next round|See the result/ }).click();
  }
  const result = page.getByRole("region", { name: "Result" });
  await expect(result.getByRole("list", { name: "How it went" }).getByRole("listitem")).toHaveCount(5);
});

test("R851 the squad says which slot to work on", async ({ page }) => {
  await openStarter(page);
  await page.goto("/season");
  await expect(page.getByText(/^Your \w+ slot is empty\./)).toBeVisible();
  await page.getByRole("button", { name: "Generate my best team" }).click();
  await expect(page.getByText("Your best cards are in.")).toBeVisible();
});
