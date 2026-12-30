// Starts Promptfoo with this project's Python, its results kept in this folder, and no questions,
// answers or attacks sent to Promptfoo's servers.
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadSettings } from "./settings.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const python = join(here, "..", ".venv", "bin", "python");
const args = process.argv.slice(2);
if (args[0] === "eval") args.push("--no-share", "--no-cache", "--no-progress-bar");
loadSettings();
const run = spawnSync(join(here, "node_modules", ".bin", "promptfoo"), args, {
  cwd: here,
  stdio: "inherit",
  env: {
    ...process.env,
    PROMPTFOO_PYTHON: python,
    PROMPTFOO_CONFIG_DIR: join(here, ".promptfoo"),
    PROMPTFOO_DISABLE_TELEMETRY: "1",
    PROMPTFOO_DISABLE_UPDATE: "1",
    PROMPTFOO_DISABLE_SHARING: "1",
    PROMPTFOO_DISABLE_REMOTE_GENERATION: "1", // attacks are written and graded with your own key
    PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION: "1",
  },
});
if (run.error) console.error(`Promptfoo did not start (${run.error.message}). Run: npm install --prefix promptfoo`);
process.exit(run.status ?? 1);
