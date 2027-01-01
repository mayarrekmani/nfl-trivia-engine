import { APP_NAME } from "../lib/brand";
import { expect, noHorizontalOverflow, test } from "./helpers";

test("R1171 a shared link carries the name, a description, a drawn picture and one address", async ({ page, request, baseURL }) => {
  await page.goto("/rollcall");
  const meta = (key: string) => page.locator(`meta[property="${key}"], meta[name="${key}"]`).getAttribute("content");
  await expect(page).toHaveTitle(APP_NAME);
  expect(await meta("description")).toContain("football");
  expect(await meta("og:title")).toBe(APP_NAME);
  expect(await meta("og:description")).toBeTruthy();
  expect(await meta("twitter:card")).toBe("summary_large_image");
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", /^https:\/\/nfl-trivia-engine\.vercel\.app\/rollcall$/);
  const image = await meta("og:image");
  const res = await request.get(baseURL + new URL(image!).pathname);
  expect(res.headers()["content-type"]).toBe("image/png");
  expect((await res.body()).length).toBeLessThan(300_000);
});

test("R1173 the privacy note is one tap from every page", async ({ page }) => {
  await page.goto("/who");
  await page.getByRole("contentinfo").getByRole("link", { name: "Privacy" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Privacy" })).toBeVisible();
  await expect(page.getByText("No email address is ever asked for or stored.")).toBeVisible();
  await noHorizontalOverflow(page);
});
