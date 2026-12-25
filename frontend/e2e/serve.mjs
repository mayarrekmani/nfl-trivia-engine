// Builds the e2e copy of the app (its own API address, its own directory) and serves it.
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";

const [port, apiPort] = [process.argv[2] ?? "3100", process.argv[3] ?? "8100"];
const env = { ...process.env, NEXT_DIST_DIR: ".next-e2e", NEXT_PUBLIC_API_URL: `http://localhost:${apiPort}`, NEXT_PUBLIC_DEV_PAGES: "1" };
const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const r = spawnSync(process.execPath, [next, "build"], { stdio: "inherit", env });
if (r.status) process.exit(r.status);
Object.assign(process.env, env);
process.argv = [process.execPath, next, "start", "--port", port]; // in this process, so Playwright can stop it
createRequire(import.meta.url)(next);
