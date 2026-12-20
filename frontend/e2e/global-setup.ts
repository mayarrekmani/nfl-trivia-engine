import { execFileSync } from "node:child_process";
import { PY, backendDir, dumpPath } from "./env";

/** Runs once, after the e2e API has seeded its database: writes the league to a JSON file for the tests. */
export default function globalSetup(): void {
  execFileSync(PY, ["tests/seed_e2e.py", "--dump", dumpPath], { cwd: backendDir, stdio: "inherit" });
}
