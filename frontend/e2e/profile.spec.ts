import axeCore from "axe-core";
import { expect, noHorizontalOverflow, test } from "./helpers";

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

test("R200 R201 R202 team and number are saved, survive a reload, sign-up and log-in", async ({ page }, info) => {
  const name = `kit_${info.project.name}_${info.retry}`, password = "a long test password";
  const check = async (number: string, team: string) => {
    await page.goto("/profile");
    await expect(page.getByLabel("Jersey number")).toHaveValue(number);
    await expect(page.getByLabel("Favorite team").locator("option:checked")).toHaveText(team);
  };
  const choose = async (number: string, team: string) => {
    await page.getByLabel("Jersey number").fill(number);
    await page.getByLabel("Favorite team").selectOption({ label: team });
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.getByText("Saved.")).toBeVisible();
  };
  await page.goto("/profile");
  const picker = page.getByLabel("Favorite team");
  await expect(picker.locator("option").nth(2)).toBeAttached();
  const [first, second] = (await picker.locator("option").allTextContents()).slice(1);
  await choose("00", first);
  const me = page.locator(".hud").getByRole("link", { name: /Edit profile/ });
  await expect(me).toContainText("#00");
  await expect(me).toHaveAttribute("title", new RegExp(first));
  await check("00", first);
  await noHorizontalOverflow(page);

  await page.goto("/account");
  await page.getByRole("button", { name: "I need an account" }).click();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  await check("00", first); // imported
  await choose("7", second);
  await check("7", second);

  await page.goto("/account");
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Log in" })).toBeVisible();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  await expect(page.locator(".hud")).toContainText("#7");
  await check("7", second);
  await choose("12", "None");
  await check("12", "None");
});

test("R605 jersey number 100 is refused, never cut to 10", async ({ page }) => {
  await page.goto("/profile");
  const box = page.getByLabel("Jersey number");
  await box.fill("100");
  await expect(box).toHaveValue("100");
  await page.getByRole("button", { name: "Save" }).click();
  expect(await box.evaluate((el: HTMLInputElement) => el.validity.patternMismatch)).toBe(true);
  await expect(page.getByText("Saved.")).toBeHidden();
});
