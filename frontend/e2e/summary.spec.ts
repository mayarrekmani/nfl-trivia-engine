import { answer, expect, otherName, playerByHeadshot, startWho, test } from "./helpers";

test("R820 R821 R822 a right answer ends in a verdict, a summary that matches the server and one next step", async ({ page }) => {
  const t = await startWho(page);
  await page.waitForTimeout(1100); // faster than a person can read earns nothing
  const paid = page.waitForResponse((r) => r.url().endsWith("/progress/claim"));
  await answer(page, t.display_name);
  const sent = await (await paid).json();
  await expect(page.getByText("Correct!", { exact: true })).toBeVisible();
  const reward = page.getByTestId("reward");
  await expect(reward).toContainText(`+${sent.xp} XP`);
  await expect(reward).toContainText(`+${sent.coins} coins`);
  await expect(reward).toContainText(`This round: ${sent.correct} correct, ${sent.points} points.`);
  expect(sent.points).toBeGreaterThan(0);
  await reward.getByText("How rewards work").click();
  await expect(reward.getByText("Nothing costs real money.", { exact: false })).toBeVisible();
  await expect(page.getByRole("button", { name: "Next round" })).toBeVisible();
});

test("R820 giving up and missing are told apart, in words", async ({ page }) => {
  await startWho(page);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByText("You gave up", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Next round" }).click();
  await expect(page.getByText("3 attempts left")).toBeVisible();
  // the second round has its own player: a "wrong" name must miss that one, not the first
  const src = await page.getByRole("img", { name: "Mystery player headshot" }).getAttribute("src");
  const second = playerByHeadshot(src!);
  for (let i = 0; i < 3; i++) await answer(page, otherName(second.player_id, i));
  await expect(page.getByText("Not this time", { exact: true })).toBeVisible();
});
