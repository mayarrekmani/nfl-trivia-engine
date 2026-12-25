import { expect, metaLoaded, noHorizontalOverflow, openStarter, test } from "./helpers";

const ROUTES = ["/", "/who", "/roulette", "/detective", "/dreamteam", "/grid", "/connections", "/endless", "/daily", "/leaderboard", "/hall", "/packs", "/collection", "/season", "/battles", "/account", "/profile", "/nope"];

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
    expect([...new Set(bad)]).toEqual([]);
  });
}
