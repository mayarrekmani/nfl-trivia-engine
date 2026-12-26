import { expect, openStarter, test } from "./helpers";

test("R850 a battle says why each round went and recaps the match", async ({ page }) => {
  await openStarter(page);
  await page.goto("/battles");
  await page.getByRole("button", { name: "Fight stage 1" }).click();
  const call = page.getByRole("group", { name: "Call a stat" });
  for (let i = 0; i < 5; i++) {
    let called = "";
    if (i < 4) { // the last round has one stat left, so nothing to call
      const second = call.getByRole("button").nth(1);
      await second.click();
      await expect(second).toHaveAttribute("aria-pressed", "true");
      called = (await second.innerText()).replace("✓", "").trim();
    }
    await page.locator(".hand .pick").first().click();
    await page.getByRole("button", { name: /^Lock in/ }).click();
    await expect(page.locator(".why")).toContainText(/decided it: \d+ against \d+|was called and both had/);
    if (called) await expect(page.locator(".why")).toContainText(new RegExp(called, "i"));
    await page.getByRole("button", { name: /Next round|See the result/ }).click();
  }
  const result = page.getByRole("region", { name: "Result" });
  await expect(result.getByRole("list", { name: "How it went" }).getByRole("listitem")).toHaveCount(5);
  await page.getByRole("button", { name: "Back to battles" }).click();
  await page.getByText("Recent battles (1)").click();
  await expect(page.getByText(/Stage 1, .*Won|Stage 1, .*Lost|Stage 1, .*Draw/)).toBeVisible();
});

test("R851 the squad says which slot to work on", async ({ page }) => {
  await openStarter(page);
  await page.goto("/season");
  await expect(page.getByText(/^Your \w+ slot is empty\./)).toBeVisible();
  await page.getByRole("button", { name: "Generate my best lineup" }).click();
  await expect(page.getByText("Your best cards are in.")).toBeVisible();
});
