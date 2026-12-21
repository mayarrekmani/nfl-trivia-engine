// Behaviour every mode shares, run on all three screens: settings between rounds, errors, lost responses,
// double clicks, focus and announcements.
import type { Page } from "@playwright/test";
import {
  acceptedName, answer, answerBox, expect, metaLoaded, nextRoundResponse, playerByHeadshot, roundOver, scoreboard, suggestion, test,
  type StatChallenge,
} from "./helpers";

test.use({ reducedMotion: "reduce" });

interface Screen {
  name: string;
  path: string;
  start: string;
  stat: boolean;
  /** What the live region says when the new challenge is on screen. */
  announce: RegExp;
}
const SCREENS: Screen[] = [
  { name: "who", path: "/who", start: "Start round", stat: false, announce: /Mystery player|New challenge|headshot|Name the player/i },
  { name: "roulette", path: "/roulette", start: "Start round", stat: true, announce: /New challenge/ },
  { name: "wheels", path: "/wheels", start: "Spin", stat: true, announce: /Landed on|Moved|No wheel changed/ },
];
type Ch = StatChallenge & { headshot_url?: string };

const isStart = (r: import("@playwright/test").Response) => /\/game\/(generate|next)$/.test(r.url()) && r.request().method() === "POST";
async function begin(page: Page, s: Screen, fill: () => Promise<void> = async () => {}): Promise<Ch> {
  await page.goto(s.path);
  await metaLoaded(page);
  await fill();
  const got = page.waitForResponse((r) => isStart(r) && r.status() === 201);
  await page.getByRole("button", { name: s.start }).click();
  return (await (await got).json()) as Ch;
}
/** A name that answers the challenge correctly. */
function rightName(s: Screen, ch: Ch): string {
  return s.stat ? acceptedName(ch) : playerByHeadshot(ch.headshot_url!).display_name;
}
const live = (page: Page) => page.locator("[aria-live]");

for (const s of SCREENS) {
  test.describe(s.name, () => {
    test("settings changed between rounds apply to the next round", async ({ page }) => {
      await page.goto(s.path);
      await metaLoaded(page);
      if (s.name !== "wheels") await page.getByLabel("Difficulty").selectOption({ label: s.name === "who" ? "Medium" : "Easy" });
      const first = page.waitForResponse((r) => isStart(r) && r.status() === 201);
      await page.getByRole("button", { name: s.start }).click();
      await first;
      await expect(answerBox(page)).toBeVisible();
      await page.getByRole("button", { name: /End round|Give up/ }).click();
      await page.getByRole("button", { name: "Play again" }).click();
      const hard = page.getByLabel("Difficulty");
      if (s.name !== "wheels") await hard.selectOption({ label: "Hard" }); // the wheels pick difficulty themselves
      const second = page.waitForResponse((r) => isStart(r) && r.status() === 201);
      await page.getByRole("button", { name: s.start }).click();
      const ch = (await (await second).json()) as Ch;
      if (s.name !== "wheels") expect(ch.difficulty).toBe("hard");
      await page.getByRole("button", { name: /End round|Give up/ }).click();
      await expect(roundOver(page)).toBeVisible();
      const req = page.waitForRequest((r) => /\/game\/(generate|next)$/.test(r.url()));
      const next = await nextRoundResponse(page);
      if (s.name !== "wheels") {
        expect((await req).postData() ?? "").toContain("hard");
        expect(((await next.json()) as Ch).difficulty).toBe("hard");
      }
    });

    test("settings with no valid challenge leave a usable form and a readable message", async ({ page }) => {
      await page.goto(s.path);
      await page.route("**/game/generate", (r) =>
        r.fulfill({ status: 409, contentType: "application/json", body: JSON.stringify({ detail: "no_valid_combination" }) }),
      );
      await page.getByRole("button", { name: s.start }).click();
      await expect(page.getByRole("alert").filter({ hasText: /./ }).first()).toBeVisible();
      await expect(page.getByText("no_valid_combination")).toHaveCount(0);
      await expect(page.getByRole("button", { name: s.start })).toBeEnabled();
      await page.unroute("**/game/generate");
      await page.getByRole("button", { name: s.start }).click();
      await expect(answerBox(page)).toBeVisible();
    });

    test("an answer whose response is lost ends in the reveal and shows as counted", async ({ page }) => {
      const ch = await begin(page, s, async () => {
        await page.getByRole("radio", { name: "One answer" }).check();
      });
      const name = rightName(s, ch);
      await page.route("**/game/validate", async (route) => {
        await route.fetch(); // the server handles it; the browser never hears back
        await route.abort("connectionreset");
      });
      await answer(page, name);
      const lost = page.getByRole("alert").filter({ hasText: "Could not reach" });
      await expect(lost.or(roundOver(page))).toBeVisible();
      if (await lost.isVisible()) {
        await page.unroute("**/game/validate");
        await page.getByRole("button", { name: "Try again" }).click();
      }
      await expect(roundOver(page)).toBeVisible({ timeout: 15_000 });
      await expect(scoreboard(page)).toContainText("1/1", { timeout: 15_000 }); // fetched after the reveal
      if (s.stat) await expect(page.getByRole("table", { name: "Your answers" })).toContainText(name);
      else await expect(page.getByRole("heading", { name })).toBeVisible();
    });

    test("a failed stats request does not cover a live round", async ({ page }) => {
      await page.route(/\/game\/session\/[0-9a-f-]+$/, (r) => r.abort("connectionrefused"));
      const ch = await begin(page, s);
      await expect(answerBox(page)).toBeVisible();
      await expect(page.getByRole("alert").filter({ hasText: "Could not reach" })).toHaveCount(0);
      await answer(page, rightName(s, ch));
      await expect(roundOver(page)).toBeVisible();
    });

    test("focus goes to the answer box on start and next, and to the heading after Play again", async ({ page }) => {
      await begin(page, s);
      await expect(answerBox(page)).toBeFocused();
      await expect(live(page).filter({ hasText: s.announce }).first()).toBeAttached();
      await page.getByRole("button", { name: /End round|Give up/ }).click();
      await expect(roundOver(page)).toBeFocused();
      await nextRoundResponse(page);
      await expect(answerBox(page)).toBeFocused();
      await expect(live(page).filter({ hasText: s.announce }).first()).toBeAttached();
      await page.getByRole("button", { name: /End round|Give up/ }).click();
      await page.getByRole("button", { name: "Play again" }).click();
      await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
    });
  });
}

for (const s of SCREENS.slice(1)) {
  test(`${s.name}: starting before the season lists load still works`, async ({ page }) => {
    await page.route("**/meta", async (r) => {
      await new Promise((ok) => setTimeout(ok, 1500));
      await r.fallback();
    });
    await page.goto(s.path);
    const got = page.waitForResponse((r) => isStart(r));
    await page.getByRole("button", { name: s.start }).click();
    expect((await got).status()).toBe(201);
    await expect(answerBox(page)).toBeVisible();
  });
}

for (const s of SCREENS) {
  test(`${s.name}: a slow score request does not block the first answer`, async ({ page }) => {
    await page.route("**/game/session/*", async (r) => {
      await new Promise((ok) => setTimeout(ok, 6000));
      await r.fallback().catch(() => undefined); // the page may be gone by then
    });
    const ch = await begin(page, s);
    await answer(page, rightName(s, ch)); // sent at once, or the helper fails
    await expect(roundOver(page)).toBeVisible({ timeout: 4000 });
    await expect(scoreboard(page)).toContainText("1/1");
  });
}

test("clicking a suggestion twice sends one answer", async ({ page }) => {
  const s = SCREENS[0];
  const ch = await begin(page, s);
  const t = playerByHeadshot(ch.headshot_url!);
  let sent = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/game/validate")) sent++;
  });
  await (await suggestion(page, t.display_name, t.player_id)).dblclick();
  await expect(roundOver(page)).toBeVisible();
  expect(sent).toBe(1);
});
