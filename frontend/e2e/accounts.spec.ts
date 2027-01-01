import { answer, expect, noHorizontalOverflow, startWho, test } from "./helpers";

const PASSWORD = "a long test password";

test("R62 R63 R65 sign up, score, see the board, change the password and delete", async ({ page, context, browserName }, info) => {
  const name = `fan_${info.project.name.replace("phone-", "p_")}_${info.retry}`; // no hyphens in usernames
  await page.goto("/account");
  await page.getByRole("button", { name: "I need an account" }).click();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  // Playwright's WebKit will not keep or send a Secure cookie over http://localhost, so the session cannot be
  // used further here; production is https. docs/phone-check.md covers it on a real iPhone.
  if (browserName === "webkit") return;
  const cookie = (await context.cookies()).find((c) => c.name === "sid");
  expect(cookie).toMatchObject({ httpOnly: true, secure: true, sameSite: "Lax", domain: "localhost" });

  // logging out right after signing up offers the log-in form, not a second sign-up
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Log in" })).toBeVisible();
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();

  const target = await startWho(page);
  await page.waitForTimeout(2200); // faster answers do not count on the leaderboard
  await answer(page, target.display_name);
  await expect(page.getByRole("heading", { name: "Round over" })).toBeVisible();

  await page.goto("/leaderboard");
  await page.getByLabel("Mode", { exact: true }).selectOption("player_identification");
  const row = page.getByRole("row", { name: new RegExp(`${name} \\(you\\)`) });
  await expect(row).toBeVisible();
  await page.getByLabel("All-time").check();
  await expect(row).toBeVisible();
  // R604: no level is preselected, so scores made at any level show, and the Daily has none to pick
  await expect(page.getByLabel("Difficulty")).toHaveValue("");
  await page.getByLabel("Mode", { exact: true }).selectOption("daily");
  await expect(page.getByLabel("Difficulty")).toHaveCount(0);
  await noHorizontalOverflow(page);

  await page.goto("/account");
  await expect(page.getByRole("rowheader", { name: "Who's That Player" })).toBeVisible();
  await noHorizontalOverflow(page);
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("status").filter({ hasText: "logged out" })).toBeVisible();
  await page.getByLabel("Username").fill(name);
  await page.getByLabel("Password").fill("not the password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Wrong username or password." })).toBeVisible();
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();

  await page.getByLabel("Current password").fill(PASSWORD);
  await page.getByLabel("New password").fill("another long password");
  await page.getByRole("button", { name: "Change password" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Password changed." })).toBeVisible();
  await page.getByLabel("Password, to confirm").fill("another long password");
  await page.getByRole("button", { name: "Delete my account" }).click();
  await expect(page.getByRole("status").filter({ hasText: "deleted" })).toBeVisible();
  await page.goto("/leaderboard");
  await page.getByLabel("Mode", { exact: true }).selectOption("player_identification");
  await expect(page.getByLabel("Mode", { exact: true })).toHaveValue("player_identification");
  await expect(page.getByRole("row", { name: new RegExp(name) })).toHaveCount(0);
});

for (const width of [768, 1024, 1240, 1280]) {
  test(`R38 the header fits at ${width}px with every link`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/account");
    await expect(page.getByRole("link", { name: "Leaderboard" }).first()).toBeAttached();
    await noHorizontalOverflow(page);
  });
}
