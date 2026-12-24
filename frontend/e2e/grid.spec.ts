import axeCore from "axe-core";
import { expect, noHorizontalOverflow, test } from "./helpers";

test("R55 a guess uses one of nine, and giving up shows who fit", async ({ page }, info) => {
  await page.goto("/grid");
  await page.getByRole("button", { name: "Start a grid" }).click();
  await expect(page.getByText("9 guesses left.")).toBeVisible();
  const squares = page.getByRole("button", { name: /: empty/ });
  await expect(squares).toHaveCount(9);
  await squares.first().click();
  const box = page.getByRole("combobox", { name: /^Player for / });
  await box.fill("Nobody Real");
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(page.getByText("No player goes by that name. No guess used.")).toBeVisible();
  await expect(page.getByText("9 guesses left.")).toBeVisible();
  await noHorizontalOverflow(page);
  await page.screenshot({ path: `test-results/grid-${info.project.name}.png`, fullPage: true });
  await page.getByRole("button", { name: "Give up" }).click();
  await expect(page.getByRole("heading", { name: "Some who fit" })).toBeVisible();
  await page.getByRole("button", { name: "New grid" }).click();
  await expect(page.getByText("9 guesses left.")).toBeVisible();
});

test("R660 R662 the grid is large, and teams and colleges are crests that say what they mean", async ({ page }) => {
  // the e2e league draws random criteria, so the headers are pinned to one of each kind
  await page.route("**/grid/start", async (route) => {
    const res = await route.fetch();
    const body = await res.json();
    body.rows[0] = { kind: "college", value: "Michigan", label: "Played at Michigan", color: "#00274C", color2: "#FFCB05" };
    body.cols[0] = { kind: "draft", value: "pinned", label: "Pinned words" };
    await route.fulfill({ response: res, json: body });
  });
  await page.goto("/grid");
  await page.getByRole("button", { name: "Start a grid" }).click();
  const crest = page.getByRole("img", { name: "Played at Michigan" });
  await expect(crest).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "Pinned words" })).toHaveText("Pinned words");
  await crest.focus();
  await expect(crest.getByText("Played at Michigan")).toBeVisible();
  const cell = (await page.getByRole("button", { name: /: empty/ }).first().boundingBox())!;
  expect(cell.height).toBeGreaterThanOrEqual(page.viewportSize()!.width > 700 ? 180 : 90);
  expect(cell.width).toBeGreaterThanOrEqual(page.viewportSize()!.width > 700 ? 180 : 70);
  await noHorizontalOverflow(page);
  await page.evaluate(axeCore.source);
  await page.waitForTimeout(400);
  expect(await page.evaluate(async () => (await (window as unknown as { axe: typeof axeCore }).axe.run()).violations.map((v) => `${v.id}: ${v.nodes[0].html}`))).toEqual([]);
});

test("R661 a filled square shows the player's picture", async ({ page }) => {
  await page.route("**/grid/guess", async (route) => {
    const res = await route.fetch();
    const body = await res.json();
    body.cells[0] = { ...body.cells[0], player_id: "x", name: "Pat Example", points: 40, eligible: 5,
      picture: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='8' height='8'/>",
      credit: "A. Author, CC BY-SA 4.0", credit_url: "https://commons.wikimedia.org/wiki/File:Test.jpg" };
    await route.fulfill({ response: res, json: body });
  });
  await page.goto("/grid");
  await page.getByRole("button", { name: "Start a grid" }).click();
  await page.getByRole("button", { name: /: empty/ }).first().click();
  await page.getByRole("combobox", { name: /^Player for / }).fill("Nobody Real");
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(page.locator(".square.done img")).toHaveAttribute("src", /^data:image/);
  await expect(page.getByRole("link", { name: "A. Author, CC BY-SA 4.0" })).toHaveAttribute("href", /commons\.wikimedia/);
});
