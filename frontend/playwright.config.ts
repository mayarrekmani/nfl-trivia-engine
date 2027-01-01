import { defineConfig, devices } from "@playwright/test";
import { API_PORT, PY, WEB_PORT, backendDir, e2eDatabaseUrl } from "./e2e/env";

const CROSS = /(hub|newplayer|responsive|nav|howto|squad|endless|rollcall|who|dreamspin|battles|waking|phone|share)\.spec\.ts/;
// sign-up too on the two phone-sized projects (R1152)
const PHONE = [CROSS, /accounts\.spec\.ts/];

// Own ports and database: e2e never collides with `npm run dev` or touches the development data.
export default defineConfig({
  testDir: "e2e",
  outputDir: process.env.E2E_OUT ?? "test-results",
  globalSetup: "./e2e/global-setup.ts", // dumps the seeded league once for every worker
  fullyParallel: true,
  workers: 2,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: "retain-on-failure",
    // the first-visit walkthrough is modal; only howto.spec starts as a brand new browser
    storageState: { cookies: [], origins: [{ origin: `http://localhost:${WEB_PORT}`, localStorage: [{ name: "huddle-howto", value: "1" }] }] },
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "mobile", use: { ...devices["Desktop Chrome"], viewport: { width: 360, height: 740 }, hasTouch: true } },
    // the other engines run the journeys and layout checks; the full suite runs in Chromium (phase9-decisions)
    { name: "firefox", testMatch: CROSS, use: { ...devices["Desktop Firefox"] } },
    { name: "webkit", testMatch: CROSS, use: { ...devices["Desktop Safari"] } },
    { name: "phone-webkit", testMatch: PHONE, use: { ...devices["iPhone 13"], viewport: { width: 360, height: 740 } } },
    { name: "phone-android", testMatch: PHONE, use: { ...devices["Pixel 7"] } },
  ],
  webServer: [
    {
      // Reseed (drop and recreate trivia_e2e), then serve it.
      command: `"${PY}" tests/seed_e2e.py && "${PY}" -m uvicorn app.main:app --port ${API_PORT}`,
      cwd: backendDir,
      env: { DATABASE_URL: e2eDatabaseUrl(), CORS_ORIGINS: `http://localhost:${WEB_PORT}`, RATE_LIMIT: "false", FEATURES: "everything", SURPRISE_CHANCE: "0", MILESTONE_CHANCE: "0", ROLLCALL_FILE: ".scratch-rollcall.json" },
      url: `http://localhost:${API_PORT}/health`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: `node e2e/serve.mjs ${WEB_PORT} ${API_PORT}`,
      url: `http://localhost:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 300_000,
    },
  ],
});
