import axeCore from "axe-core";
import { expect, openStarter, test } from "./helpers";

test("R330 the album turns pages by key and button, labels every slot and sticks new cards in", async ({ page }) => {
  await openStarter(page);
  await page.getByRole("link", { name: "Stick them in your album" }).click();
  const album = page.getByRole("region", { name: "Album" });
  await expect(album.getByRole("button", { name: /^Slot \d+, .+, owned.*, new$/ }).first()).toBeVisible();
  await expect(album.getByText(/^\d+ \/ \d+ on this page/)).toBeVisible();
  const title = album.getByRole("heading", { level: 2 });
  await album.getByText(/^Contents, \d+ pages$/).click();
  await album.locator(".toc button").first().click();
  const first = await title.innerText();
  await album.getByRole("button", { name: "Next page" }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(title).not.toHaveText(first);
  await album.getByRole("button", { name: "Previous page" }).click();
  await expect(title).toHaveText(first);

  await page.getByLabel("Show only missing").check();
  const missing = page.getByRole("img", { name: /^Slot \d+, .+, missing$/ }).first();
  await expect(missing).toBeVisible();
  await expect(missing).not.toContainText(/Common|Uncommon|Rare|Elite|Iconic/);
  await expect(page.locator(".sticker")).toHaveCount(0);
  await page.getByLabel("Show only missing").uncheck();

  // viewing a card takes its NEW ribbon off, for good
  await page.getByLabel("Show only owned").check();
  const sticker = page.locator(".sticker.fresh").first();
  const name = await sticker.locator(".slot-name").innerText();
  await sticker.click();
  await expect(page.getByRole("dialog", { name })).toBeVisible();
  await page.getByRole("button", { name: "Close" }).click();
  await page.reload();
  await page.getByLabel("Show only owned").check();
  await expect(page.locator(".sticker", { hasText: name }).first()).not.toHaveClass(/fresh/);
});

test("R330 the album fits a phone and passes axe", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await openStarter(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/collection");
  await expect(page.getByRole("region", { name: "Album" })).toBeVisible();
  await page.evaluate(axeCore.source);
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});

test("R672 the faces are on the stickers as soon as the Collection loads", async ({ page }) => {
  await openStarter(page);
  await page.goto("/collection");
  await page.getByLabel("Show only owned").check();
  const faces = page.locator(".sticker .slot-art img");
  await expect(faces).toHaveCount(5); // no click needed
  await expect(faces.first()).toHaveAttribute("loading", "lazy");
});

test("R936 the collection filters by team and sorts by name", async ({ page }) => {
  await openStarter(page);
  await page.goto("/collection");
  await page.getByLabel("Sort by").selectOption("name");
  const names = await page.locator(".slot .slot-name").allTextContents();
  expect(names.length).toBeGreaterThan(20);
  expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b)));
  await page.getByLabel("Team").selectOption({ index: 1 });
  expect(await page.locator(".slot").count()).toBeLessThan(names.length);
});
