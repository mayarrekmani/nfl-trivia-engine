import { writeFileSync } from "node:fs";
import type { Page } from "@playwright/test";
import { expect, test } from "./helpers";

interface Seen { fcp: number; lcp: number; cls: number; kib: number; requests: number; shifts: string[] }

/** A mid-range phone on a slow 4G link, so the numbers move when the page gets heavier. */
async function meter(page: Page) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 150, downloadThroughput: 200_000, uploadThroughput: 90_000 });
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  let bytes = 0, requests = 0;
  cdp.on("Network.requestWillBeSent", () => requests++);
  cdp.on("Network.loadingFinished", (e) => (bytes += e.encodedDataLength));
  await page.addInitScript(() => {
    const w = window as unknown as { perf: { lcp: number; cls: number; shifts: string[] } };
    w.perf = { lcp: 0, cls: 0, shifts: [] };
    new PerformanceObserver((l) => { for (const e of l.getEntries()) w.perf.lcp = e.startTime; }).observe({ type: "largest-contentful-paint", buffered: true });
    new PerformanceObserver((l) => {
      for (const e of l.getEntries() as unknown as { value: number; hadRecentInput: boolean; sources?: { node?: Element }[] }[]) {
        if (e.hadRecentInput) continue;
        w.perf.cls += e.value;
        w.perf.shifts.push(`${e.value.toFixed(3)} ${(e.sources ?? []).map((s) => `${s.node?.nodeName}.${s.node?.className ?? ""}`).join(" ")}`);
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
  return async (): Promise<Seen> => {
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(1500);
    const m = await page.evaluate(() => ({ fcp: performance.getEntriesByName("first-contentful-paint")[0]?.startTime ?? 0, ...(window as unknown as { perf: { lcp: number; cls: number; shifts: string[] } }).perf }));
    return { ...m, kib: Math.round(bytes / 1024), requests };
  };
}

// Budgets (R1162). Weight and shift are stable; paint times are loose, because CI machines differ.
const BUDGET: Record<string, Omit<Seen, "shifts">> = {
  home: { fcp: 5000, lcp: 8000, cls: 0.1, kib: 380, requests: 60 },
  play: { fcp: 5000, lcp: 8000, cls: 0.1, kib: 350, requests: 36 },
  rollcall: { fcp: 5000, lcp: 8000, cls: 0.1, kib: 350, requests: 34 },
  pack: { fcp: 5000, lcp: 8000, cls: 0.1, kib: 350, requests: 46 },
};

test.describe.configure({ mode: "serial" });
test.setTimeout(90_000);

for (const [name, path] of [["home", "/"], ["play", "/endless"], ["rollcall", "/rollcall"], ["pack", "/packs"]] as const)
  test(`R1161 R1162 ${name} stays inside its budget`, async ({ page }, info) => {
    test.skip(info.project.name !== "mobile", "measured once, at 360 px");
    const read = await meter(page);
    await page.goto(path);
    if (name === "pack") {
      await page.getByRole("button", { name: "Open your Starter pack" }).click();
      await expect(page.getByRole("heading", { name: "Your pack" })).toBeVisible();
    }
    const seen = await read();
    console.log("PERF", name, JSON.stringify(seen));
    writeFileSync(`test-results/perf-${name}.json`, JSON.stringify(seen));
    const b = BUDGET[name];
    for (const k of ["fcp", "lcp", "cls", "kib", "requests"] as const) expect.soft(seen[k], k).toBeLessThanOrEqual(b[k]);
  });
