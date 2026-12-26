import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, metaLoaded, noHorizontalOverflow, test } from "./helpers";
import { backendDir } from "./env";

/** The fixture list the seed wrote: the only one, so it is today's. */
const answers = () =>
  (JSON.parse(readFileSync(join(backendDir, ".scratch-rollcall.json"), "utf8"))[0].answers as { name: string }[]).map((a) => a.name);

test("R1041 R1042 R1043 R1045 a whole Roll Call: start, name, resume, give up, reveal", async ({ page }) => {
  const names = answers();
  await page.goto("/");
  await metaLoaded(page);
  await page.getByRole("link", { name: /Today's Roll Call/ }).click();
  const bodies: string[] = [];
  page.on("response", async (r) => {
    if (r.url().includes("/rollcall") && r.request().resourceType() === "fetch") bodies.push(await r.text().catch(() => ""));
  });
  await page.getByRole("button", { name: "Start the clock" }).click();
  const box = page.getByRole("combobox", { name: "Player name" });
  await expect(box).toBeFocused();
  await noHorizontalOverflow(page);
  await box.fill("Nobody Atall");
  await box.press("Enter");
  await expect(page.getByText("Not on the list.")).toBeVisible();
  expect(bodies.join()).not.toContain(names[1]);
  await box.fill(names[0]);
  await box.press("Escape");
  await box.press("Enter");
  await expect(page.locator(".rc-slots li.got")).toContainText(names[0]);

  await page.reload(); // the same attempt, with what is left of the clock
  await expect(page.locator(".rc-slots li.got")).toContainText(names[0]);
  await expect(page.getByRole("button", { name: "Start the clock" })).toHaveCount(0);
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: `1 of ${names.length} found` })).toBeVisible();
  await expect(page.locator(".rc-slots li.missed")).toHaveCount(names.length - 1);
  await expect(page.getByText(/Source: /)).toBeVisible();
  await expect(page.getByRole("button", { name: "Share result" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "All time" })).toBeVisible();
  await noHorizontalOverflow(page);

  await page.goto("/");
  await expect(page.getByRole("link", { name: /You found 1 of/ })).toBeVisible();
});

test("R1047 practice finds the whole list and pays nothing", async ({ page }) => {
  await page.goto("/rollcall");
  await page.getByText("Practice a past list").click();
  await page.locator(".rc-past button").first().click();
  const box = page.getByRole("combobox", { name: "Player name" });
  for (const name of answers()) {
    await box.fill(name);
    await box.press("Escape");
    await box.press("Enter");
    await expect(page.locator(".rc-slots")).toContainText(name);
  }
  await expect(page.getByRole("heading", { name: "Full list!" })).toBeVisible();
  await expect(page.getByText("Practice is unranked and pays nothing.")).toBeVisible();
});
