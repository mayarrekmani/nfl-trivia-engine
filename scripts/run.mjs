// Task runner for every OS. Usage: node scripts/run.mjs <task> [args]
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const backend = join(root, "backend");
const frontend = join(root, "frontend");
const win = process.platform === "win32";
// Root .env for every child process; variables already set win.
if (existsSync(join(root, ".env"))) process.loadEnvFile(join(root, ".env"));
const py = join(backend, ".venv", win ? "Scripts" : "bin", win ? "python.exe" : "python");
// Quote anything outside a safe set: "..." for cmd.exe, '...' for POSIX sh.
const q = (s) => {
  if (/^[\w@+=:,./-]+$/.test(s) || (win && /^[\w@+=:,./\\-]+$/.test(s))) return s;
  return win ? `"${s.replace(/"/g, '\\"')}"` : `'${s.replace(/'/g, "'\\''")}'`;
};
const cmd = (...a) => a.map(q).join(" ");

// Runs one command (shell, so npm.cmd resolves on Windows). Resolves {code, out}.
function run(command, cwd, { capture = false } = {}) {
  return new Promise((resolve) => {
    const p = spawn(command, { cwd, shell: true, stdio: capture ? ["ignore", "pipe", "pipe"] : "inherit" });
    let out = "";
    if (capture) for (const s of [p.stdout, p.stderr]) s.on("data", (d) => (out += d));
    p.on("error", (e) => resolve({ code: 1, out: out + String(e) }));
    p.on("close", (code) => resolve({ code: code ?? 1, out }));
  });
}

// Runs steps in order; every step runs even after a failure.
async function steps(list, opts) {
  let code = 0, out = "";
  for (const [c, cwd] of list) {
    const r = await run(c, cwd, opts);
    out += `$ ${c}\n${r.out}`;
    code ||= r.code;
  }
  return { code, out };
}

function findPython() {
  for (const c of [["py", "-3"], ["python3"], ["python"]]) {
    const r = spawnSync(cmd(...c, "-c", "import sys;print(sys.version_info>=(3,14))"), { shell: true, encoding: "utf8" });
    if (r.status === 0 && r.stdout.trim() === "True") return c;
  }
  throw new Error("Python 3.14 or newer is required but was not found (tried py -3, python3, python)");
}

const parts = {
  lint: () => [
    [cmd(py, "-m", "ruff", "check", "."), backend],
    [cmd(py, "-m", "ruff", "format", "--check", "."), backend],
    ["npm run lint", frontend],
  ],
  typecheck: () => [
    [cmd(py, "-m", "mypy", "app", "ingest", "backup"), backend],
    ["npm run typecheck", frontend],
  ],
  test: () => [[cmd(py, "-m", "pytest", "-q", "-n", "4", "--cov=app", "--cov=ingest", "--cov-report=term:skip-covered"), backend]],
  build: () => [["npm run build", frontend]],
  e2e: () => [["npm run e2e", frontend]],
};

async function report(names, quiet = true) {
  let failed = false;
  await Promise.all(names.map(async (n) => {
    const t = Date.now();
    const r = await steps(parts[n](), { capture: quiet });
    const s = ((Date.now() - t) / 1000).toFixed(1);
    console.log(`${r.code ? "FAIL" : "ok  "} ${n} (${s}s)`);
    if (r.code) {
      failed = true;
      console.log(r.out.trimEnd().split("\n").slice(-40).join("\n"));
    }
  }));
  return failed;
}

const tasks = {
  async setup() {
    const part = async (name, fn) => {
      const r = await fn();
      console.log(`${r.code ? "FAIL" : "ok  "} ${name}`);
      if (r.code) console.log(r.out.trimEnd().split("\n").slice(-40).join("\n"));
      return r.code;
    };
    const cap = { capture: true };
    const codes = await Promise.all([
      part("Python", async () => {
        try {
          return await steps([
            [cmd(...findPython(), "-m", "venv", join(backend, ".venv")), root],
            [cmd(py, "-m", "pip", "install", "-r", "requirements.txt"), backend],
          ], cap);
        } catch (e) {
          return { code: 1, out: e.message };
        }
      }),
      part("Node", () =>
        steps([
          [existsSync(join(frontend, "package-lock.json")) ? "npm ci" : "npm install", frontend],
          ["npx playwright install chromium firefox webkit", frontend],
        ], cap)),
      part("database", () => steps([["docker compose up -d --wait", root]], cap)),
    ]);
    return codes.some(Boolean) ? 1 : 0;
  },
  async ingest(args) {
    // bring a local database up to date first
    const m = await run(cmd(py, "-m", "alembic", "upgrade", "head"), backend);
    return m.code || (await run(cmd(py, "-m", "ingest", ...args), backend)).code;
  },
  async dev() {
    process.env.FEATURES ||= "everything";
    const kids = [
      spawn(cmd(py, "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000"), { cwd: backend, shell: true, stdio: "inherit" }),
      spawn("npx next dev -p 3000", { cwd: frontend, shell: true, stdio: "inherit" }),
    ];
    const stop = () => kids.forEach((k) => (win ? spawnSync(`taskkill /pid ${k.pid} /T /F`, { shell: true }) : k.kill("SIGTERM")));
    process.on("SIGINT", () => { stop(); process.exit(0); });
    process.on("SIGTERM", () => { stop(); process.exit(0); });
    await Promise.race(kids.map((k) => new Promise((r) => k.on("close", r))));
    stop();
    return 1;
  },
  async check() {
    const a = await report(["lint", "typecheck", "test", "build"]);
    const b = await report(["e2e"]);
    return a || b ? 1 : 0;
  },
};
for (const n of ["lint", "typecheck", "test", "build", "e2e"]) tasks[n] = async () => ((await report([n], false)) ? 1 : 0);

const [task, ...args] = process.argv.slice(2);
if (!tasks[task]) {
  console.error(`usage: node scripts/run.mjs <${Object.keys(tasks).join("|")}>`);
  process.exit(2);
}
try {
  process.exit(await tasks[task](args));
} catch (e) {
  console.error(e.message);
  process.exit(1);
}
