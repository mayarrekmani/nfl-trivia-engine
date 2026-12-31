import type { Page } from "@playwright/test";
import { expect, noHorizontalOverflow, openStarter, test } from "./helpers";

const overall = async (page: Page) => Number(await page.locator(".team-overall b").innerText());

async function builder(page: Page) {
  await openStarter(page);
  await page.goto("/season");
  await expect(page.getByRole("heading", { name: "Your squad" })).toBeVisible();
  await expect(page.locator(".lineup-slot")).toHaveCount(8);
  await expect(page.locator(".tray-card").first()).toBeVisible();
}

test("R680 a slot then a card, by keyboard alone, saved through a reload", async ({ page }) => {
  await builder(page);
  expect(await overall(page)).toBe(0);
  // press Enter on the first slot that one of the starter cards fits
  for (const slot of await page.locator(".lineup-slot").all()) {
    await slot.press("Enter");
    if (await page.locator(".tray-card").count()) break;
    await slot.press("Enter");
  }
  await page.locator(".tray-card").first().press("Enter");
  await expect(page.getByText(/ is in at /)).toBeVisible();
  const total = await overall(page);
  expect(total).toBeGreaterThan(0);
  await expect(page.getByRole("button", { name: /^Flip / })).toBeVisible(); // R630
  await page.reload();
  await expect.poll(() => overall(page)).toBe(total);
  await noHorizontalOverflow(page);
});

test("R680 a card dragged by its face onto a slot, by mouse or finger", async ({ page }, info) => {
  await builder(page);
  const card = page.locator(".tray-card").first();
  const position = (await card.locator(".small").innerText()).split(" ")[0];
  const slot = { QB: "QB", RB: "RB1", FB: "RB1", WR: "WR1", TE: "TE" }[position] ?? "DEF";
  const target = page.locator(`[data-slot="${slot}"]`);
  await target.scrollIntoViewIfNeeded();
  if (info.project.name === "mobile") {
    await page.setViewportSize({ width: 360, height: 1400 }); // board and cards on one screen
    const from = (await card.locator(".face").boundingBox())!, to = (await target.boundingBox())!;
    const cdp = await page.context().newCDPSession(page);
    const at = (x: number, y: number) => [{ x: Math.round(x), y: Math.round(y) }];
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: at(from.x + from.width / 2, from.y + from.height / 2) });
    for (let i = 1; i <= 8; i++)
      await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: at(from.x + (to.x + to.width / 2 - from.x) * (i / 8), from.y + (to.y + to.height / 2 - from.y) * (i / 8)) });
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  } else {
    await page.setViewportSize({ width: 1280, height: 1400 });
    await card.dragTo(target);
  }
  await expect(target).not.toContainText("Empty");
});

test("R955 a card dropped on a slot it cannot play is refused in words", async ({ page }) => {
  await builder(page);
  await page.setViewportSize({ width: 1280, height: 1400 });
  const card = page.locator(".tray-card").first();
  const position = (await card.locator(".small").innerText()).split(" ")[0];
  const wrong = position === "QB" ? "TE" : "QB"; // no other position may throw
  const target = page.locator(`[data-slot="${wrong}"]`);
  await target.scrollIntoViewIfNeeded();
  await card.dragTo(target);
  await expect(page.getByText(`${wrong} does not take a ${position}. It takes ${wrong}.`)).toBeVisible();
  await expect(target).toContainText("Empty");
});

test("R681 generate my best team fills it and shows the number", async ({ page }) => {
  await builder(page);
  await page.getByRole("button", { name: "Generate my best lineup" }).click();
  await expect(page.getByText("Your best cards are in.")).toBeVisible();
  expect(await overall(page)).toBeGreaterThan(0);
});

test("R241 the squad image downloads, and the old squad address lands on Season", async ({ page }) => {
  await page.goto("/squad");
  await expect(page).toHaveURL(/\/season$/);
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Download squad image" }).click()]);
  expect(download.suggestedFilename()).toBe("4th-and-knowledge-squad.png");
});
