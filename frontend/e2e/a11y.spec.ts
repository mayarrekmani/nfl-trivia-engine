// R38: WCAG A and AA rules (contrast included) in every state of every screen, in both themes.
import axeCore from "axe-core";
import type { Page } from "@playwright/test";
import { answer, answerBox, expect, metaLoaded, noHorizontalOverflow, openStarter, roundOver, test } from "./helpers";

async function clean(page: Page, state: string): Promise<void> {
  // let a pending request finish: a button keeps its faded look for an instant after it is enabled again
  for (const b of await page.getByRole("button", { name: /End round|Give up|Next round/ }).all()) await expect(b).toBeEnabled();
  await expect.poll(() => page.evaluate(() => [...document.querySelectorAll(".btn:enabled:not([aria-disabled=true])")].every((b) => getComputedStyle(b).opacity === "1"))).toBe(true);
  await page.evaluate(axeCore.source);
  const found = await page.evaluate(async () => {
    const axe = (window as unknown as { axe: typeof axeCore }).axe;
    const r = await axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"] });
    return r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => `${n.target.join(" ")} ${n.any[0]?.message ?? ""} ${n.html.slice(0, 120)}`).join(", ")}`);
  });
  expect(found, state).toEqual([]);
  await noHorizontalOverflow(page);
}

for (const colorScheme of ["light", "dark"] as const) {
  test.describe(colorScheme, () => {
    test.use({ colorScheme, reducedMotion: "reduce" });

    for (const [path, start] of [["/who", "Start round"], ["/roulette", "Start round"], ["/detective", "Start round"]]) {
      test(`R38 ${path} passes the accessibility rules in every state`, async ({ page }) => {
        await page.goto(path);
        await metaLoaded(page);
        await clean(page, "setup");
        await page.getByRole("button", { name: start, exact: true }).click();
        await expect(answerBox(page)).toBeVisible();
        await clean(page, "playing");
        await answer(page, "Nobody Real");
        await clean(page, "after an answer");
        await page.getByRole("button", { name: /End round|Give up/ }).click();
        await expect(roundOver(page)).toBeVisible();
        await clean(page, "round over");
      });
    }

    test("R38 /dreamteam passes the accessibility rules in every state", async ({ page }) => {
      await page.goto("/dreamteam");
      await clean(page, "setup");
      await page.getByRole("button", { name: "Classic" }).click();
      await page.getByRole("button", { name: "Start building" }).click();
      await expect(page.getByRole("combobox", { name: "Player for QB" })).toBeVisible();
      await clean(page, "building");
      await page.getByRole("button", { name: "Give up" }).click();
      await expect(page.getByRole("heading", { name: /of the best lineup/ })).toBeVisible();
      await clean(page, "result");
    });

    test("R531 /season passes the accessibility rules in every state", async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "no-preference" }); // the pack opening has its Skip
      await openStarter(page);
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.goto("/season");
      await page.getByRole("button", { name: "Generate my best lineup" }).click();
      await expect(page.getByText("Your best cards are in.")).toBeVisible();
      await clean(page, "start");
      await page.getByRole("button", { name: "Start season 1" }).click();
      await clean(page, "pregame");
      await page.getByRole("button", { name: "Sim game" }).click();
      const finish = page.getByRole("button", { name: "Finish the game" });
      await expect(finish.or(page.getByRole("button", { name: "Next game" }))).toBeVisible();
      if (await finish.isVisible()) await finish.click();
      await expect(page.getByRole("button", { name: "Next game" })).toBeVisible();
      await clean(page, "result");
    });

    test("R695 /battles passes the accessibility rules in every state", async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "no-preference" }); // the pack opening has its Skip
      await openStarter(page);
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.goto("/battles");
      await page.getByRole("button", { name: "Change your five" }).click();
      await expect(page.getByRole("checkbox").first()).toBeVisible();
      await clean(page, "lobby");
      await page.getByRole("button", { name: "Fight stage 1" }).click();
      await page.locator(".hand .pick").first().click();
      await clean(page, "choosing");
      await page.getByRole("button", { name: /^Lock in / }).click();
      await expect(page.getByRole("button", { name: "Next round" })).toBeVisible();
      await clean(page, "revealed");
      await page.getByRole("button", { name: "Give up" }).click();
      await page.getByRole("button", { name: "Yes, give up" }).click();
      await page.getByRole("button", { name: "Next round" }).click();
      await clean(page, "result");
    });

    test("R38 /grid passes the accessibility rules in every state", async ({ page }) => {
      await page.goto("/grid");
      await clean(page, "setup");
      await page.getByRole("button", { name: "Start a grid" }).click();
      await page.getByRole("button", { name: /: empty/ }).first().click();
      await clean(page, "playing");
      await page.getByRole("button", { name: "Give up" }).click();
      await expect(page.getByRole("heading", { name: "Some who fit" })).toBeVisible();
      await clean(page, "over");
    });

    test("R38 /daily passes the accessibility rules in every state", async ({ page }) => {
      await page.goto("/daily");
      await expect(page.getByRole("button", { name: "Start the run" })).toBeVisible();
      await clean(page, "before");
      await page.getByRole("button", { name: "Start the run" }).click();
      await expect(answerBox(page)).toBeVisible();
      await clean(page, "playing");
    });

    test("R38 account and leaderboard pass the accessibility rules", async ({ page }, info) => {
      await page.goto("/leaderboard");
      await expect(page.getByRole("link", { name: "Log in or create an account" })).toBeVisible();
      await clean(page, "leaderboard");
      await page.goto("/account");
      await page.getByRole("button", { name: "I need an account" }).click();
      await clean(page, "sign up");
      await page.getByLabel("Username").fill(`axe_${info.project.name}_${colorScheme}_${info.retry}`);
      await page.getByLabel("Password").fill("a long test password");
      await page.getByRole("button", { name: "Create account" }).click();
      await expect(page.getByRole("heading", { name: "Delete account" })).toBeVisible();
      await clean(page, "profile");
    });

    test("R38 home and history pass the accessibility rules", async ({ page }) => {
      await page.goto("/");
      await clean(page, "home");
      await page.goto("/history");
      await expect(page.getByRole("heading", { name: "Leaderboard" })).toBeVisible();
      await clean(page, "history");
    });
  });
}

test.describe("R911", () => {
  test.use({ reducedMotion: "reduce" });
  test("R911 R912 every screen at rest, and the component examples, pass the accessibility rules", async ({ page }) => {
    test.setTimeout(90_000);
    for (const path of ["/", "/connections", "/endless", "/packs", "/collection", "/hall", "/profile", "/nope", "/dev/components"]) {
      await page.goto(path);
      await metaLoaded(page);
      await page.waitForLoadState("networkidle");
      await clean(page, path);
    }
  });
});
