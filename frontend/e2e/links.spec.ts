import { writeFileSync } from "node:fs";
import { expect, metaLoaded, openStarter, test } from "./helpers";

const ROUTES = ["/", "/who", "/roulette", "/detective", "/dreamteam", "/grid", "/connections", "/endless", "/daily", "/rollcall", "/leaderboard", "/hall", "/packs", "/collection", "/season", "/battles", "/account", "/profile", "/s/none", "/nope"];

/** Every anchor, and every element drawn with an underline, with what kind of control it is. */
const links = () =>
  [...document.querySelectorAll<HTMLElement>("body *")]
    .filter((e) => (e.tagName === "A" || getComputedStyle(e).textDecorationLine.includes("underline")) && !e.closest("nextjs-portal"))
    .map((e) => ({
      tag: e.tagName.toLowerCase(),
      text: (e.textContent || e.getAttribute("aria-label") || "").trim().replace(/\s+/g, " ").slice(0, 60),
      href: (e.getAttribute("href") ?? "").replace(/^(https?:\/\/[^/]+).*/, "$1").replace(/\?.*/, ""),
      kind: e.closest(".ext") ? "external" : e.matches(".btn") ? "button"
        : e.matches(".brand,.skip,.tile,.rc-card") || e.closest("header nav, .hud, .navlist, header") ? "navigation" : "TEXT LINK",
      underlined: getComputedStyle(e).textDecorationLine.includes("underline"),
    }));

test("R1011 R1012 R1013 no screen has a text-style link", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop");
  test.setTimeout(240_000);
  const rows = new Map<string, Set<string>>();
  const bad: string[] = [];
  const visit = async (state: string) => {
    for (const width of [1280, 360]) {
      await page.setViewportSize({ width, height: 800 });
      for (const path of ROUTES) {
        await page.goto(path);
        if (path !== "/nope" && path !== "/s/none") await metaLoaded(page);
        await page.waitForLoadState("networkidle");
        for (const l of await page.evaluate(links)) {
          const row = `| ${l.kind} | ${l.tag} | ${l.text.replace(/\|/g, "/") || "(icon)"} | ${l.href || "-"} |`;
          (rows.get(row) ?? rows.set(row, new Set()).get(row)!).add(path);
          if (l.kind === "TEXT LINK" || (l.underlined && l.kind !== "external")) bad.push(`${state} ${width} ${path}: ${l.tag} "${l.text}"`);
        }
      }
    }
  };
  await visit("new player");
  await openStarter(page); // cards, so the collection, squad and battles have their links
  await visit("with cards");
  if (process.env.AUDIT) {
    const table = [...rows].sort(([a], [b]) => a.localeCompare(b)).map(([row, paths]) => `${row} ${[...paths].join(" ")} |`);
    writeFileSync("../docs/audit/link-audit.md", `# Link audit (R1011)

Every anchor and underlined element on every screen, at 1280 and 360 px, for a new player and one with cards.
Regenerate with \`AUDIT=1 npx playwright test links --project=desktop\` in \`frontend/\`.

Kinds: **button** is a design-system button; **navigation** is the header, menu, player bar, hub tiles, brand and skip link;
**external** is another site (credits, licences, data source), marked with an icon and "(opens another site)". No text links remain.
A new text link fails CI through the lint rule in \`frontend/eslint.config.mjs\`.

## Links that only show in some states (all buttons or external)
| Text | Where |
|---|---|
| Back to the hub for your next goal; Open it; Packs | Reward summary after a round |
| Stick them in your album; Go to the hub for your next goal | Pack reveal |
| Claim your Ultimate pack; See the leaderboard; Log in; Daily Connections | Daily run, after it ends |
| Trophy case | Hub, once an achievement is earned |
| Back to the hub | Error and not-found screens |
| Collection | Battles, with a full hand |
| Photo credits (external) | Cards, grid, Dream Team, battles, collection, squad |

## Every screen

| Kind | Element | Text | Goes to | Seen on |
|---|---|---|---|---|
${table.join("\n")}
`);
  }
  expect([...new Set(bad)]).toEqual([]);
});
