import { expect, metaLoaded, noHorizontalOverflow, openStarter, test } from "./helpers";

const ROUTES = ["/", "/who", "/roulette", "/detective", "/dreamteam", "/grid", "/connections", "/endless", "/daily", "/rollcall", "/leaderboard", "/hall", "/packs", "/collection", "/season", "/battles", "/account", "/profile", "/privacy", "/nope"];

/** Controls shorter or narrower than 44 px. A link inside a sentence is exempt, as is a control whose label is big enough. */
const small = () =>
  [...document.querySelectorAll<HTMLElement>("a,button,input,select,summary")].filter((e) => {
    const box = (e.closest("label") ?? e).getBoundingClientRect();
    if (!box.width || !box.height || getComputedStyle(e).visibility === "hidden" || e.closest(".sr-only,.skip")) return false;
    if (e.tagName === "A" && e.closest("p, li, td, th") && getComputedStyle(e).display === "inline") return false;
    return box.height < 43.5 || box.width < 43.5;
  }).map((e) => `${e.tagName} ${e.className} "${(e.textContent || e.getAttribute("aria-label") || "").trim().slice(0, 30)}" ${Math.round((e.closest("label") ?? e).getBoundingClientRect().width)}x${Math.round((e.closest("label") ?? e).getBoundingClientRect().height)}`);

for (const width of [360, 1280]) {
  test(`R915 no sideways scroll and 44 px targets on every screen at ${width} px`, async ({ page }) => {
    test.setTimeout(90_000);
    await page.setViewportSize({ width, height: 740 });
    await openStarter(page); // cards, so the collection, squad and battles have controls
    const bad: string[] = [];
    for (const path of ROUTES) {
      await page.goto(path);
      await metaLoaded(page);
      await page.waitForLoadState("networkidle");
      await noHorizontalOverflow(page);
      bad.push(...(await page.evaluate(small)).map((s) => `${path}: ${s}`));
    }
    await page.goto("/dreamteam"); // the second tab has its own controls
    await page.getByRole("button", { name: "Classic" }).click();
    await expect(page.getByLabel("Three-minute timer")).toBeVisible();
    bad.push(...(await page.evaluate(small)).map((s) => `/dreamteam classic: ${s}`));
    expect([...new Set(bad)]).toEqual([]);
  });
}

test("R961 nothing in the phone header is squeezed under its neighbour", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 740 });
  await page.goto("/");
  await expect(page.locator(".hud .hud-stat").first()).toContainText("0", { timeout: 15_000 });
  const squeezed = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>(".hud .hud-stat, .hud .hud-level")].filter((e) => e.scrollWidth > e.offsetWidth + 1).map((e) => e.className));
  expect(squeezed).toEqual([]);
});
