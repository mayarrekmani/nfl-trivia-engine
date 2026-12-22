import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { friendly } from "../lib/errors";
import { backendDir } from "./env";

const files = (dir: string): string[] =>
  readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? files(join(dir, e.name)) : e.name.endsWith(".py") ? [join(dir, e.name)] : []));

test("R304 every fixed API refusal reads as a sentence, never as developer text", () => {
  const source = files(join(backendDir, "app")).map((f) => readFileSync(f, "utf8")).join("\n");
  const found = [...source.matchAll(/(?:HTTPException|PackError|SquadError)\(\s*(\d{3}),\s*"([^"]+)"/g)];
  expect(found.length).toBeGreaterThan(30);
  for (const [, status, detail] of found) {
    const text = friendly(detail, Number(status));
    expect(text, detail).toMatch(/^[A-Z].*[.!?]$/);
    expect(text, detail).not.toMatch(/_|header|session_id|player_id|season_range|Idempotency/i);
  }
  expect(friendly("body.password: String should have at least 8 characters", 422)).toBe("Your password needs at least 8 characters.");
  expect(friendly("body.row: Input should be a valid integer", 422)).not.toContain("body.");
});
