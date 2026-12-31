// Mode 2, Statistical Roulette: R8-R13, R17-R19, R37-R39 through the real UI, API and seeded database.
import type { Page } from "@playwright/test";
import { misses,
  answer, answerBox, candidates, eligibleOf, endRound, expect, expectSeen, metaLoaded, nextRoundResponse, nextStatUntil, noHorizontalOverflow, roundOver,
  scoreboard, startStat, submitWithEnter, startStatRound, test, type StatChallenge,
} from "./helpers";

test.use({ reducedMotion: "reduce" }); // the wheel lands at once; one test below checks the animated path

const PATH = "/roulette";
const strong = (ch: StatChallenge) => eligibleOf(ch).filter((c) => c.uniq);
const lowOnes = (ch: StatChallenge) => candidates(ch).filter((c) => c.uniq && c.val > 0 && c.val < ch.threshold && c.played);

/** An unlimited easy round whose answer set offers what the test needs. */
async function unlimited(page: Page, need: (ch: StatChallenge) => boolean) {
  const first = await startStat(page, PATH, { difficulty: "Easy", round: "Unlimited answers", team: true });
  const ch = await nextStatUntil(page, first, need);
  return ch;
}

test("R10 R11 R17 R19 correct, duplicate, unknown, too low and wrong team in one unlimited round", async ({ page }) => {
  const ch = await unlimited(page, (c) =>
    strong(c).length >= 3 && lowOnes(c).length > 0 &&
    candidates(c).some((x) => x.uniq && x.val >= c.threshold && !x.played));
  const [a, b, spare] = strong(ch);
  const low = lowOnes(ch)[0];
  const noTeam = candidates(ch).find((x) => x.uniq && x.val >= ch.threshold && !x.played)!;

  await answer(page, a.display_name);
  await expect(page.getByText(`Good: ${a.display_name}`, { exact: false }).first()).toBeVisible();
  await expect(scoreboard(page)).toContainText("100");
  await answer(page, b.display_name);
  await expect(scoreboard(page)).toContainText("210"); // streak: 100 + 110

  await answer(page, a.display_name); // a duplicate never scores twice
  await expect(page.getByText(`${a.display_name} already counted`, { exact: false })).toBeVisible();
  await expect(scoreboard(page)).toContainText("210");
  await answer(page, "Zzyzx Nobodyman");
  await expect(page.getByText("No player by that name", { exact: false })).toBeVisible();
  await answer(page, low.display_name);
  await expect(page.getByText("too low", { exact: false }).first()).toBeVisible();
  await answer(page, noTeam.display_name);
  await expect(page.getByText(`no games for ${ch.team!.team_id}`, { exact: false }).first()).toBeVisible();

  const ok = page.getByRole("list", { name: "Accepted answers" });
  await expect(ok.getByRole("listitem")).toHaveCount(2);
  await expect(page.getByRole("list", { name: "Tries that did not count" })).toContainText("duplicate");
  // R13: nothing of the eligible set shows before the round ends
  await expect(page.getByRole("table", { name: /Best answers/ })).toHaveCount(0);
  expect(await page.content()).not.toContain(spare.display_name);

  await endRound(page).click();
  await expect(roundOver(page)).toBeFocused();
  await expect(page.getByRole("table", { name: "Your answers" })).toContainText(a.display_name);
  const best = page.getByRole("table", { name: /Best answers/ });
  await expect(best).toBeVisible();
  await expect(best).toContainText(strong(ch)[0].display_name);
  await expect(answerBox(page)).toHaveCount(0);
});

test("R12 a one-answer round ends on the first correct answer", async ({ page }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", round: "One answer" });
  const [a] = eligibleOf(ch).filter((c) => c.uniq);
  await answer(page, a.display_name);
  await expect(roundOver(page)).toBeVisible();
  await expect(page.getByText("You named a player who counts.")).toBeVisible();
  await expect(page.getByRole("table", { name: /Best answers/ })).toBeVisible();
});

test("R12 a one-answer round ends after three incorrect answers", async ({ page }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", round: "One answer" });
  const wrong = misses(ch);
  for (const w of wrong) await answer(page, w.display_name);
  await expect(roundOver(page)).toBeVisible();
  await expect(page.getByText("No player counted.")).toBeVisible();
  await expect(scoreboard(page)).toContainText("0/3");
});

test("R12 a timed round locks input when time runs out and says so", async ({ page }) => {
  test.setTimeout(75_000);
  const ch = await startStat(page, PATH, { difficulty: "Easy", round: "Timed", limit: 15 });
  const [a] = eligibleOf(ch).filter((c) => c.uniq);
  await answer(page, a.display_name);
  await expect(scoreboard(page)).toContainText(/\b1[0-5]\d\b/); // 100 plus up to +50% for time left
  await expect(roundOver(page)).toBeVisible({ timeout: 40_000 });
  await expect(page.getByText(/Time\. The round is over\. You named 1/)).toBeVisible();
  await expect(answerBox(page)).toHaveCount(0);
  await expect(page.getByRole("table", { name: /Best answers/ })).toBeVisible();
});

test("R9 with the team constraint off the card says any team", async ({ page }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", round: "One answer", team: false });
  expect(ch.team).toBeNull();
  await expect(page.getByText("Any team", { exact: true })).toBeVisible();
  const [a] = eligibleOf(ch).filter((c) => c.uniq);
  await answer(page, a.display_name);
  await expect(roundOver(page)).toBeVisible();
});

test("R9 the card shows the team when one is drawn", async ({ page }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", team: true });
  await expect(page.getByText(ch.team!.team_id, { exact: true }).first()).toBeVisible();
});

test("R8 R29 postseason on is stated in the rules", async ({ page }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", postseason: true });
  expect(ch.include_postseason).toBe(true);
  await expect(page.getByText(/postseason/i).first()).toBeVisible();
});

test("R23 next round gives a new challenge and keeps the totals", async ({ page }) => {
  const first = await startStat(page, PATH, { difficulty: "Easy", round: "One answer" });
  const [a] = eligibleOf(first).filter((c) => c.uniq);
  await answer(page, a.display_name);
  const second = (await (await nextRoundResponse(page)).json()) as StatChallenge;
  expect(second.challenge_id).not.toBe(first.challenge_id);
  await expect(answerBox(page)).toBeVisible();
  await expect(scoreboard(page)).toContainText("100");
});

test("R19 history and leaderboard list the round", async ({ page }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", round: "One answer" });
  const [a] = eligibleOf(ch).filter((c) => c.uniq);
  await answer(page, a.display_name);
  await expect(roundOver(page)).toBeVisible();
  await page.goto("/history");
  const rounds = page.getByRole("table", { name: "Rounds played in this browser session" });
  await expect(rounds).toContainText("Statistical Roulette");
  await expect(rounds).toContainText(`${a.display_name} (correct)`);
  await expect(page.getByRole("table", { name: /Best sessions on this server/ })).toContainText("Statistical Roulette");
});

test("R37 no response before the round ends names an eligible player, except one the user named", async ({ page, net }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", round: "Unlimited answers", team: true });
  const named = strong(ch)[0];
  await answer(page, named.display_name);
  await expect(page.getByText(`Good: ${named.display_name}`, { exact: false }).first()).toBeVisible();
  await answer(page, "Zzyzx Nobodyman");
  await expect(page.getByText("No player by that name", { exact: false })).toBeVisible();
  const eligible = eligibleOf(ch).filter((c) => c.player_id !== named.player_id);
  expect(eligible.length).toBeGreaterThan(0);
  const before = (await net.bodies()).filter((b) => !b.url.includes("/players/search"));
  expect(before.length).toBeGreaterThan(2);
  for (const b of before)
    for (const e of eligible) {
      expect(b.body, b.url).not.toContain(e.player_id);
      expect(b.body, b.url).not.toContain(e.display_name);
    }
  await endRound(page).click();
  await expect(roundOver(page)).toBeVisible();
  await expectSeen(net, eligible[0].player_id); // positive control: the reveal does list them
});

test("R39 an unreachable API shows an error and retry recovers", async ({ page, net }) => {
  await page.goto(PATH);
  await metaLoaded(page);
  net.down = true;
  await page.getByRole("button", { name: "Start round" }).click();
  const alert = page.getByRole("alert").filter({ hasText: "Could not reach" });
  await expect(alert).toBeVisible();
  net.down = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(answerBox(page)).toBeVisible();
  await expect(alert).toHaveCount(0);
  net.errors.length = 0; // cutting the API is the point; Firefox logs it
});

test("R38 the round is playable with the keyboard alone", async ({ page }) => {
  const ch = await startStat(page, PATH, { difficulty: "Easy", round: "One answer" });
  const a = strong(ch)[0];
  await expect(answerBox(page)).toBeFocused(); // a new round puts focus where the player types
  await page.keyboard.type(a.display_name);
  await expect(page.getByRole("option").first()).toBeVisible();
  await submitWithEnter(page);
  await expect(roundOver(page)).toBeFocused();
  await page.getByRole("button", { name: "Next round" }).focus();
  await page.keyboard.press("Enter");
  await expect(answerBox(page)).toBeVisible();
});

test("R38 reduced motion lands the wheel at once; normal motion still lands", async ({ page }) => {
  await page.goto(PATH);
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(answerBox(page)).toBeVisible({ timeout: 1500 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.getByRole("button", { name: /End round|Give up/ }).click();
  await page.getByRole("button", { name: "Next round" }).click();
  await expect(answerBox(page)).toBeVisible({ timeout: 8000 });
});

test("R38 nothing overflows horizontally in any state", async ({ page }) => {
  await page.goto(PATH);
  await noHorizontalOverflow(page);
  const ch = await startStatRound(page, { difficulty: "Easy", round: "Unlimited answers" });
  await expect(answerBox(page)).toBeVisible();
  await noHorizontalOverflow(page);
  const [a] = strong(ch);
  await answer(page, a.display_name);
  await answer(page, "Zzyzx Nobodyman");
  await noHorizontalOverflow(page);
  await endRound(page).click();
  await expect(roundOver(page)).toBeVisible();
  await noHorizontalOverflow(page);
});

test("R39 the setup form refuses an impossible time limit", async ({ page }) => {
  await page.goto(PATH);
  await page.getByRole("radio", { name: "Timed" }).check();
  await page.getByLabel("Time limit in seconds").fill("5");
  await expect(page.getByText("Enter a number from 15 to 300.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Start round" })).toBeDisabled();
});
