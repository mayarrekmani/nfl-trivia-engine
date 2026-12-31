// Mode 1, "Who's that player?": R1-R7, R17-R19, R31-R39 through the real UI, API and seeded database.
import {
  answer, answerBox, expect, expectSeen, league, nextRound, noHorizontalOverflow, otherName, playerByHeadshot, roundOver,
  scoreboard, startRound, submitWithEnter, startWho, suggestion, test,
} from "./helpers";

test("R1 R3 R17 a typed name wins the round and scores", async ({ page }) => {
  const t = await startWho(page);
  await expect(page.getByRole("img", { name: "Mystery player headshot" })).toBeVisible();
  await expect(page.getByText("3 attempts left")).toBeVisible();
  await answer(page, t.display_name);
  await expect(roundOver(page)).toBeVisible();
  await expect(page.getByText("You named the player.")).toBeVisible();
  await expect(page.getByRole("heading", { name: t.display_name })).toBeVisible();
  await expect(scoreboard(page)).toContainText("150"); // medium x1.5
});

test("R2 case and accents do not matter", async ({ page }) => {
  const t = await startWho(page);
  await answer(page, t.display_name.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase());
  await expect(page.getByText("You named the player.")).toBeVisible();
});

test("R3 picking a suggestion answers by player id", async ({ page }) => {
  const t = await startWho(page);
  const option = await suggestion(page, t.display_name, t.player_id);
  const sent = page.waitForRequest((r) => r.url().endsWith("/game/validate"));
  await option.click();
  expect((await sent).postDataJSON()).toMatchObject({ player_id: t.player_id });
  await expect(roundOver(page)).toBeVisible();
});

test("a wrong answer costs one attempt and is listed", async ({ page }) => {
  const t = await startWho(page);
  const other = otherName(t.player_id);
  await answer(page, other);
  await expect(page.getByText("Not this player. 2 attempts left.")).toBeVisible();
  await expect(page.getByRole("list", { name: "Tries that did not count" })).toContainText(other);
  await expect(roundOver(page)).toHaveCount(0);
  await expect(scoreboard(page)).toContainText("0/1");
});

test("an unknown name costs no attempt", async ({ page }) => {
  await startWho(page);
  await answer(page, "Zzyzx Nobodyman");
  await expect(page.getByText("No player by that name", { exact: false })).toBeVisible();
  await expect(page.getByText("3 attempts left")).toBeVisible();
  await expect(scoreboard(page)).toContainText("0/0");
});

test("three misses end the round and reveal the player", async ({ page }) => {
  const t = await startWho(page);
  for (let i = 0; i < 3; i++) await answer(page, otherName(t.player_id, i));
  await expect(scoreboard(page)).toContainText("0/3");
  await expect(roundOver(page)).toBeVisible();
  await expect(page.getByText("Here is who it was.")).toBeVisible();
  await expect(page.getByRole("heading", { name: t.display_name })).toBeVisible();
});

test("R4 give up reveals identity, span, teams and key statistics", async ({ page }) => {
  const t = await startWho(page);
  await expect(page.getByRole("heading", { name: t.display_name })).toHaveCount(0); // R37 on screen
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeFocused();
  await expect(page.getByRole("heading", { name: t.display_name })).toBeVisible();
  const p = league().players.find((x) => x.player_id === t.player_id)!;
  await expect(page.getByText(`${p.first_season} to ${p.last_season}`)).toBeVisible();
  await expect(page.getByText("Position", { exact: true })).toBeVisible();
  await expect(page.getByText("Teams", { exact: true })).toBeVisible();
  await expect(page.getByRole("table", { name: /Key statistics/ })).toBeVisible();
});

test("R5 next round brings a different player and keeps the totals", async ({ page }) => {
  const a = await startWho(page);
  await answer(page, a.display_name);
  const b = await nextRound(page);
  expect(b.player_id).not.toBe(a.player_id);
  await expect(roundOver(page)).toHaveCount(0);
  await expect(page.getByRole("img", { name: "Mystery player headshot" })).toBeVisible();
  await expect(scoreboard(page)).toContainText("150");
});

test("R17 streak raises the next score", async ({ page }) => {
  const a = await startWho(page);
  await answer(page, a.display_name);
  const b = await nextRound(page);
  await answer(page, b.display_name);
  await expect(scoreboard(page)).toContainText("315"); // 150 + 165
});

test("R17 a miss resets the streak", async ({ page }) => {
  const a = await startWho(page);
  await answer(page, a.display_name);
  await nextRound(page);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeVisible();
  const c = await nextRound(page);
  await answer(page, c.display_name);
  await expect(scoreboard(page)).toContainText("300"); // 150 + 150: the give-up reset the streak
});

test("R6 a broken image shows the fallback and the round stays playable", async ({ page, net }) => {
  net.brokenImages = true;
  const t = await startWho(page);
  await expect(page.getByRole("img", { name: "Photo unavailable" })).toBeVisible();
  await answer(page, t.display_name);
  await expect(roundOver(page)).toBeVisible();
});

test("R6 a missing headshot shows the fallback", async ({ page }) => {
  let original = "";
  await page.route("**/game/generate", async (route) => {
    if (route.request().postDataJSON().ahead) return route.continue(); // the round prepared ahead has no body
    const res = await route.fetch();
    const body = await res.json();
    original = body.headshot_url;
    await route.fulfill({ response: res, json: { ...body, headshot_url: null } });
  });
  await page.goto("/who");
  await page.getByLabel("Difficulty").selectOption({ label: "Medium" });
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(page.getByRole("img", { name: "Photo unavailable" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Mystery player headshot" })).toHaveCount(0);
  await answer(page, playerByHeadshot(original).display_name);
  await expect(roundOver(page)).toBeVisible();
});

test("R12 R18 a timed round ends by itself when time runs out", async ({ page }) => {
  test.setTimeout(75_000);
  const t = await startRound((await page.goto("/who"), page), { difficulty: "Medium", round: "Timed", limit: 15 });
  await expect(page.getByText(/Starts in|^\d:\d\d$/).first()).toBeVisible();
  await expect(roundOver(page)).toBeVisible({ timeout: 40_000 });
  await expect(page.getByRole("heading", { name: t.display_name })).toBeVisible();
});

test("R7 the player filter picks only active or only retired players", async ({ page }) => {
  const retired = await startWho(page, { difficulty: "Random", players: "Retired only" });
  expect(retired.active).toBe(false);
  await page.getByRole("button", { name: "Give up" }).click();
  await page.getByRole("button", { name: "Play again" }).click();
  const active = await startRound(page, { players: "Active only" });
  expect(active.active).toBe(true);
});

test("R5 the difficulty setting is shown on the challenge", async ({ page }) => {
  await startWho(page, { difficulty: "Expert" });
  await expect(page.getByText("expert", { exact: true })).toBeVisible();
});

test("R19 history lists the round and the leaderboard shows the session", async ({ page }) => {
  await page.goto("/history");
  await expect(page.getByText("No rounds yet.", { exact: false })).toBeVisible();
  await page.goto("/who");
  const t = await startRound(page, { difficulty: "Medium" });
  await answer(page, t.display_name);
  await expect(roundOver(page)).toBeVisible();
  await page.goto("/history");
  const rounds = page.getByRole("table", { name: "Rounds played in this browser session" });
  await expect(rounds).toContainText("Who's that player?");
  await expect(rounds).toContainText(`${t.display_name} (correct)`);
  await expect(rounds).toContainText("Finished");
  const board = page.getByRole("table", { name: /Best sessions on this server/ });
  await expect(board.getByRole("row")).not.toHaveCount(1); // header plus at least one session
  await expect(board).toContainText("Who's that player?");
});

test("R39 the leaderboard has an empty or filled state, never a blank", async ({ page }) => {
  await page.goto("/history");
  await expect(page.getByRole("heading", { name: "Leaderboard" })).toBeVisible();
  await expect(page.getByText(/No scores yet|Best sessions on this server/).first()).toBeVisible();
});

test("R38 the theme toggle switches and persists", async ({ page }) => {
  await page.goto("/who");
  const toggle = page.getByRole("button", { name: "Dark theme" });
  const before = await toggle.getAttribute("aria-pressed");
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-pressed", before === "true" ? "false" : "true");
  const theme = await page.evaluate(() => document.documentElement.dataset.theme);
  expect(["light", "dark"]).toContain(theme);
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme!);
});

test("R39 an unreachable API shows an error and retry recovers", async ({ page, net }) => {
  await page.goto("/who");
  await page.waitForLoadState("networkidle"); // cut the API after the page has woken it
  net.down = true;
  await page.getByRole("button", { name: "Start round" }).click();
  const alert = page.getByRole("alert").filter({ hasText: "Could not reach" });
  await expect(alert).toBeVisible();
  net.down = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("img", { name: "Mystery player headshot" })).toBeVisible();
  await expect(alert).toHaveCount(0);
  net.errors.length = 0; // cutting the API is the point; Firefox logs it
});

test("R38 the whole round is playable with the keyboard alone", async ({ page }) => {
  const t = await startWho(page); // the form is submitted with Enter below, so no pointer
  await expect(answerBox(page)).toBeVisible();
  for (let i = 0; i < 25 && !(await answerBox(page).evaluate((el) => el === document.activeElement)); i++)
    await page.keyboard.press("Tab");
  await expect(answerBox(page)).toBeFocused();
  await page.keyboard.type(t.display_name.slice(0, Math.max(2, t.display_name.indexOf(" ") + 3)));
  await expect(page.getByRole("option").first()).toBeVisible();
  await page.keyboard.press("ArrowDown");
  await submitWithEnter(page);
  const giveUp = page.getByRole("button", { name: "Give up" });
  await expect(giveUp.and(page.locator(":enabled")).or(roundOver(page))).toBeVisible(); // the answer has been judged
  if (await giveUp.isVisible()) { // the first suggestion was another player
    await giveUp.focus();
    await page.keyboard.press("Enter");
  }
  await expect(roundOver(page)).toBeFocused();
  await page.getByRole("button", { name: "Next round" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("img", { name: "Mystery player headshot" })).toBeVisible();
});

test("R38 nothing overflows horizontally in any state", async ({ page }) => {
  await page.goto("/who");
  await noHorizontalOverflow(page);
  const t = await startRound(page, { difficulty: "Medium" });
  await expect(page.getByRole("img", { name: "Mystery player headshot" })).toBeVisible();
  await noHorizontalOverflow(page);
  await answer(page, t.display_name);
  await expect(roundOver(page)).toBeVisible();
  await noHorizontalOverflow(page);
  await page.goto("/history");
  await expect(page.getByRole("heading", { name: "Leaderboard" })).toBeVisible();
  await noHorizontalOverflow(page);
});

test("R37 no response before the reveal carries the target's name or id", async ({ page, net }) => {
  const t = await startWho(page);
  await answer(page, otherName(t.player_id));
  await expect(page.getByText("Not this player. 2 attempts left.")).toBeVisible();
  await answer(page, "Zzyzx Nobodyman");
  await expect(page.getByText("No player by that name", { exact: false })).toBeVisible();
  const before = (await net.bodies()).filter((b) => !b.url.includes("/players/search"));
  expect(before.length).toBeGreaterThan(2);
  for (const b of before) {
    expect(b.body, b.url).not.toContain(t.player_id);
    expect(b.body, b.url).not.toContain(t.display_name);
  }
  expect(await page.content()).not.toContain(t.display_name);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(roundOver(page)).toBeVisible();
  await expectSeen(net, t.player_id); // positive control: the reveal does carry it
});

test("R1004 a broken image keeps its box, shows the drawing and is tried once more", async ({ page, net }) => {
  net.brokenImages = true;
  let asked = 0;
  page.on("request", (r) => { if (r.url().startsWith("https://img.example.test/")) asked++; });
  await startWho(page);
  await expect(page.getByRole("img", { name: "Photo unavailable" })).toBeVisible();
  const box = await page.locator(".headshot").boundingBox();
  await expect.poll(() => asked).toBe(2);
  await page.waitForTimeout(2500);
  expect(asked).toBe(2);
  expect(await page.locator(".headshot").boundingBox()).toEqual(box);
});
