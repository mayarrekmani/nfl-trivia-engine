import { expect, test } from "./helpers";

test("R925 a reload keeps the grid and the spin draft on the table", async ({ page }) => {
  await page.goto("/grid");
  await page.getByRole("button", { name: "Start a grid" }).click();
  const squares = page.getByRole("button", { name: /: empty/ });
  await expect(squares).toHaveCount(9);
  const rows = await page.locator("table.grid th").allTextContents();
  await page.reload();
  await expect(squares).toHaveCount(9);
  await expect(page.locator("table.grid th")).toHaveText(rows);

  await page.goto("/dreamteam");
  await page.getByRole("button", { name: "Start the draft" }).click();
  await expect(page.getByRole("heading", { name: /^Pick 1: / })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: /^Pick 1: / })).toBeVisible();
});

for (const [path, start, call, shown] of [
  ["/grid", "Start a grid", "**/grid/start", "9 guesses left."],
  ["/connections", "Start round", "**/connections/start", "One guess"],
  ["/dreamteam", "Start the draft", "**/dreamteam/spin/start", "Pick 1:"],
  ["/endless", "Start a run", "**/endless/next", "Lives 3 of 3"],
  ["/who", "Start round", "**/game/generate", "Who is this player?"],
  ["/daily", "Start the run", "**/daily/run", "Not played yet today."],
] as const) {
  test(`R927 ${path} offers a retry after a dropped request`, async ({ page, net }) => {
    await page.goto(path);
    await page.route(call, (r) => r.abort(), { times: 1 });
    await page.getByRole("button", { name: start }).click();
    const retry = page.getByRole("button", { name: "Try again" });
    await expect(retry).toBeVisible();
    await retry.click();
    await expect(page.getByText(shown).first()).toBeVisible();
    net.errors.length = 0; // the dropped request is the point
  });
}

test("R928 a finished question can be reported from a fixed list", async ({ page }) => {
  await page.goto("/who");
  await page.getByRole("button", { name: "Start round" }).click();
  await page.getByRole("button", { name: "Give up" }).click();
  await page.getByText("Report this question").click();
  await page.getByRole("button", { name: "The question is unclear" }).click();
  await expect(page.getByText("Thanks. The report was saved.")).toBeVisible();
});

test("R921 every mode says what it is and what the level means before it starts", async ({ page }) => {
  for (const path of ["/who", "/roulette", "/detective", "/connections", "/grid", "/dreamteam", "/endless"]) {
    await page.goto(path);
    await expect(page.getByText(/players|well-known|level is picked/i).first(), path).toBeVisible();
    await expect(page.getByText(/^(Well-known|Any player|A level)/).first(), path).toBeVisible();
  }
});

test("R922 every mode is one heading, then start and answer by keyboard", async ({ page }) => {
  for (const [path, start] of [["/who", "Start round"], ["/roulette", "Start round"], ["/detective", "Start round"], ["/connections", "Start round"], ["/grid", "Start a grid"], ["/dreamteam", "Start the draft"], ["/endless", "Start a run"]]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 }), path).toHaveCount(1);
    await expect(page.getByRole("button", { name: start }), path).toBeEnabled();
    await page.getByRole("button", { name: start }).press("Enter");
    await expect(page.getByRole("button", { name: start }), path).toHaveCount(0);
    await page.keyboard.press("Tab");
    await expect(page.locator(":focus"), path).toBeVisible();
  }
});
