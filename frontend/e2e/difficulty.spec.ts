// H3: the global difficulty, and easy Who's That Player as multiple choice.
import { answerBox, expect, noHorizontalOverflow, roundOver, test } from "./helpers";

test.use({ level: null }); // these specs need the real saved level

const level =(page: import("@playwright/test").Page, name: string) => page.getByRole("radio", { name, exact: true });

test("the difficulty selector changes and survives a reload", async ({ page }) => {
  await page.goto("/");
  await expect(level(page, "Easy")).toBeChecked();
  const saved = page.waitForResponse((r) => r.url().endsWith("/progress/difficulty") && r.ok());
  await level(page, "Hard").check();
  await saved;
  await page.reload();
  await expect(level(page, "Hard")).toBeChecked();
});

test("easy Who's That Player offers four choices and picking one plays the round", async ({ page }) => {
  await page.goto("/who");
  await page.getByLabel("Difficulty").selectOption({ label: "Easy" });
  await page.getByRole("button", { name: "Start round" }).click();
  const choices = page.getByRole("group", { name: "Choose the player" }).getByRole("button");
  await expect(choices).toHaveCount(4);
  await expect(answerBox(page)).toHaveCount(0);
  const sent = page.waitForRequest((r) => r.url().endsWith("/game/validate"));
  await choices.first().click();
  expect((await sent).postDataJSON()).toHaveProperty("answer");
  await expect(roundOver(page).or(page.getByText(/attempts? left/).first())).toBeVisible();
});

test("R801 a wrong choice cannot be picked again", async ({ page }) => {
  await page.goto("/who");
  await page.getByLabel("Difficulty").selectOption({ label: "Easy" });
  await page.getByRole("button", { name: "Start round" }).click();
  const choices = page.getByRole("group", { name: "Choose the player" }).getByRole("button");
  await expect(choices).toHaveCount(4);
  for (let i = 0; i < 4; i++) {
    await choices.nth(i).click();
    await expect(roundOver(page).or(page.getByText(/attempts? left\./).first())).toBeVisible();
    if (await roundOver(page).count()) return; // the first pick was right
    await expect(choices.nth(i)).toBeDisabled();
    return;
  }
});

test("medium Who's That Player keeps the typed box", async ({ page }) => {
  await page.goto("/who");
  await page.getByLabel("Difficulty").selectOption({ label: "Medium" });
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(answerBox(page)).toBeVisible();
  await expect(page.getByRole("group", { name: "Choose the player" })).toHaveCount(0);
});

test("the hub with the selector fits 360px", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await expect(level(page, "Easy")).toBeVisible();
  await noHorizontalOverflow(page);
});

test("R315 one difficulty: it can be changed between rounds and every start screen shows it", async ({ page }) => {
  await page.goto("/who");
  await page.getByLabel("Difficulty").selectOption({ label: "Medium" });
  await page.getByRole("button", { name: "Start round" }).click();
  await expect(answerBox(page)).toBeVisible();
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(level(page, "Medium")).toBeChecked();
  const saved = page.waitForResponse((r) => r.url().endsWith("/progress/difficulty") && r.ok());
  await level(page, "Easy").check();
  await saved;
  await page.getByRole("button", { name: "Next round" }).click();
  await expect(page.getByRole("group", { name: "Choose the player" })).toBeVisible();
  await expect(page.getByText("Type a name above")).toHaveCount(0);
  await page.goto("/detective");
  await expect(page.getByLabel("Difficulty")).toHaveValue("easy");
  await page.goto("/grid");
  await expect(level(page, "Easy")).toBeChecked();
});
