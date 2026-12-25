import { expect, noHorizontalOverflow, test } from "./helpers";

test("R812 the same three groups on desktop and phone, by keyboard", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  const main = page.getByRole("navigation", { name: "Main" });
  await main.getByText("Collect", { exact: true }).press("Enter");
  await expect(main.getByRole("link", { name: "Packs" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(main.getByRole("link", { name: "Packs" })).toBeHidden();
  await main.getByText("Play", { exact: true }).click();
  await main.getByRole("link", { name: "Grid" }).click();
  await expect(page).toHaveURL(/\/grid$/);
  await expect(main.getByRole("link", { name: "Grid" })).toBeHidden(); // the list closes on arrival

  await page.setViewportSize({ width: 360, height: 740 });
  await page.getByText("Menu", { exact: true }).click();
  const menu = page.getByRole("navigation", { name: "Menu" });
  for (const group of ["Play", "Collect", "Compete"]) await expect(menu.getByRole("group", { name: group })).toBeVisible();
  await expect(menu.getByRole("button", { name: /Vibrate/ })).toBeVisible();
  await noHorizontalOverflow(page);
});

test("R812 an unknown address has a way back", async ({ page }) => {
  await page.goto("/nope");
  await expect(page.getByRole("heading", { name: "Out of bounds" })).toBeVisible();
  await page.getByRole("link", { name: "Back to the hub" }).click();
  await expect(page).toHaveURL(/\/$/);
});

test("R914 the current screen is marked in the navigation and Back returns where you were", async ({ page }) => {
  await page.goto("/");
  await page.goto("/grid");
  await expect(page.locator('header a[aria-current="page"]').first()).toHaveAttribute("href", "/grid");
  await page.goto("/packs");
  await expect(page.locator('header a[aria-current="page"]').first()).toHaveAttribute("href", "/packs");
  await page.goBack();
  await expect(page).toHaveURL(/\/grid$/);
});
