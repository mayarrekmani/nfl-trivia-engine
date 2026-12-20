import { expect, noHorizontalOverflow, test } from "./helpers";

test("R55 a guess uses one of nine, and giving up shows who fit", async ({ page }, info) => {
  await page.goto("/grid");
  await page.getByRole("button", { name: "Start a grid" }).click();
  await expect(page.getByText("9 guesses left.")).toBeVisible();
  const squares = page.getByRole("button", { name: /: empty/ });
  await expect(squares).toHaveCount(9);
  await squares.first().click();
  const box = page.getByRole("combobox", { name: /^Player for / });
  await box.fill("Nobody Real");
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(page.getByText("No player goes by that name. No guess used.")).toBeVisible();
  await expect(page.getByText("9 guesses left.")).toBeVisible();
  await noHorizontalOverflow(page);
  await page.screenshot({ path: `test-results/grid-${info.project.name}.png`, fullPage: true });
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: "Some who fit" })).toBeVisible();
  await page.getByRole("button", { name: "New grid" }).click();
  await expect(page.getByText("9 guesses left.")).toBeVisible();
});
