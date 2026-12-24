import { expect, test } from "./helpers";

const open = async (page: import("@playwright/test").Page) => {
  await page.goto("/ultimate");
  await page.locator(".utile").first().click();
};

test("R643 the card face shows the five stats", async ({ page }) => {
  await open(page);
  const face = page.locator(".ucard-front .ucard-stats");
  for (const s of ["STR", "SPD", "SKL", "DEF", "CLT"]) await expect(face.getByText(s, { exact: true })).toBeVisible();
  for (const v of await face.locator("dd").allInnerTexts()) expect(Number(v)).toBeLessThanOrEqual(100);
});

test("R630 a card flips by click, F or the Flip control, both ways, with no server call", async ({ page }) => {
  await open(page);
  const card = page.getByRole("button", { name: /^Flip / });
  await expect(card.getByText("Flip", { exact: true })).toBeVisible();
  const calls: string[] = [];
  page.on("request", (r) => { if (r.method() === "POST") calls.push(r.url()); });
  await card.getByText("Flip", { exact: true }).click();
  await expect(card).toHaveAttribute("aria-pressed", "true");
  await card.press("f");
  await expect(card).toHaveAttribute("aria-pressed", "false");
  await card.click();
  await expect(card).toHaveAttribute("aria-pressed", "true");
  expect(calls).toEqual([]);
});

test("R630 reduced motion cross-fades instead of turning", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await open(page);
  await expect(page.locator(".ucard-side.front")).toHaveCSS("transition-property", "opacity");
});
