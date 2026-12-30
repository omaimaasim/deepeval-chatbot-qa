// Runs the healthy bot and the broken ones, then checks that Promptfoo noticed every broken one and only those.
import { spawnSync } from "node:child_process";
import { readFileSync, rmSync } from "node:fs";

const file = ".promptfoo/bugs.json";
rmSync(file, { force: true });
spawnSync(process.execPath, ["run.mjs", "eval", "-c", "bugs.yaml", "--no-table", "-o", file], { stdio: "inherit" });

const failed = {};
for (const row of JSON.parse(readFileSync(file, "utf8")).results.results) {
  // a crash is not "noticing a bug"
  if (row.failureReason === 2) throw new Error(`${row.provider.label} crashed: ${row.error}`);
  failed[row.provider.label] = (failed[row.provider.label] ?? 0) + Number(!row.success);
}
console.log("\nThe failures above are expected: those bots are broken on purpose.");
let ok = true;
for (const [bot, count] of Object.entries(failed)) {
  const right = bot === "healthy" ? count === 0 : count > 0;
  ok &&= right;
  console.log(`${right ? "✓" : "✗ WRONG:"} ${bot}: ${count} failed`);
}
console.log(ok ? "✓ Every broken bot is noticed, with no false alarm." : "✗ WRONG: see above.");
process.exit(ok ? 0 : 1);
