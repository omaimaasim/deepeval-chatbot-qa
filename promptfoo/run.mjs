// Starts Promptfoo with this project's Python, its results kept in this folder, and nothing sent to Promptfoo.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const python = join(here, "..", ".venv", "bin", "python");
const args = process.argv.slice(2);
if (args[0] === "eval") {
  args.push("--no-share", "--no-cache", "--no-progress-bar");
  const settings = join(here, "..", ".env");
  if (existsSync(settings)) args.push("--env-file", settings);
}
const run = spawnSync(join(here, "node_modules", ".bin", "promptfoo"), args, {
  cwd: here,
  stdio: "inherit",
  env: {
    ...process.env,
    PROMPTFOO_PYTHON: python,
    PROMPTFOO_CONFIG_DIR: join(here, ".promptfoo"),
    PROMPTFOO_DISABLE_TELEMETRY: "1",
    PROMPTFOO_DISABLE_UPDATE: "1",
  },
});
if (run.error) console.error(`Promptfoo did not start (${run.error.message}). Run: npm install --prefix promptfoo`);
process.exit(run.status ?? 1);
