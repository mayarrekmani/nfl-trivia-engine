import { expect, noHorizontalOverflow, test } from "./helpers";

for (const motion of ["no-preference", "reduce"] as const) {
  test(`R710 the first pack opens by keyboard with motion ${motion}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: motion });
    await page.goto("/packs");
    await page.getByRole("button", { name: "Open your Starter pack" }).press("Enter");
    await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
    const skip = page.getByRole("button", { name: "Skip" });
    if (motion === "reduce") await expect(skip).toHaveCount(0); // every card is already up
    else await skip.press("Enter");
    await noHorizontalOverflow(page);
    await page.getByRole("button", { name: "Done" }).press("Enter");
    await expect(page.getByRole("heading", { level: 1, name: "Packs" })).toBeFocused();
  });
}
