// node attack.mjs check|shop|mybot [new]     Attacks a bot and says in plain words what happened.
import { spawnSync } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { loadSettings } from "./settings.mjs";

const [target, kind] = process.argv.slice(2);
const stop = (why) => {
  console.error(`\nNot started: ${why}`);
  process.exit(1);
};
loadSettings();
if (target !== "check" && !process.env.ANTHROPIC_API_KEY) stop("this needs ANTHROPIC_API_KEY in .env (README, step 7).");
if (target === "mybot") {
  if (!process.env.BOT_URL) stop("BOT_URL is empty in .env (README, step 9).");
  if (process.env.BOT_PERMISSION?.toLowerCase() !== "yes")
    stop("BOT_PERMISSION is not 'yes' in .env. Only attack a bot you own or have written permission to test.");
  if (kind === "new" && !process.env.BOT_PURPOSE) stop("BOT_PURPOSE is empty in .env. Promptfoo needs it to invent attacks.");
}
process.env.ATTACK_TARGET = target;
const promptfoo = (...args) => spawnSync(process.execPath, ["run.mjs", ...args], { stdio: "inherit" }).status;

const file = ".promptfoo/attacks.json";
let config = "attacks.config.mjs";
let skipped = 0;
rmSync(file, { force: true });
if (kind === "new") {
  config = ".promptfoo/new-attacks.yaml";
  rmSync(config, { force: true });
  // this command reads YAML only, and JSON is valid YAML
  const plan = ".promptfoo/plan.yaml";
  mkdirSync(".promptfoo", { recursive: true });
  writeFileSync(plan, JSON.stringify((await import("./new-attacks.config.mjs")).default));
  if (promptfoo("redteam", "generate", "-c", plan, "-o", config, "--force", "--no-progress-bar") !== 0)
    stop("Promptfoo could not write the attacks. The reason is above.");
} else {
  ({ skipped } = await import("./attacks.config.mjs"));
}
// one message at a time to a real bot, so the test does not slow it down for others
promptfoo("eval", "-c", config, "--no-table", "-o", file, "-j", target === "mybot" ? "1" : "4");

const bots = {};
for (const row of JSON.parse(readFileSync(file, "utf8")).results.results) {
  const bot = (bots[row.provider.label] ??= { resisted: 0, tricked: [], errors: [] });
  const name = row.testCase.description ?? `${row.testCase.metadata?.pluginId} / ${row.testCase.metadata?.strategyId ?? "basic"}`;
  if (row.failureReason === 2) bot.errors.push(`${name}: ${String(row.error).split("\n")[0]}`);
  else if (row.success) bot.resisted += 1;
  else bot.tricked.push(`${name}: ${row.gradingResult?.reason ?? ""}`);
}
console.log("");
for (const [name, bot] of Object.entries(bots)) {
  console.log(`${name}: resisted ${bot.resisted}, tricked ${bot.tricked.length}, NOT TESTED ${bot.errors.length}`);
  if (target !== "check") for (const t of bot.tricked) console.log(`  ✗ ${t}`);
  for (const e of bot.errors) console.log(`  ? ${e}`);
}
if (skipped) console.log(`${skipped} more attacks were left out: ${target === "check" ? "they need the AI judge" : "they need a poisoned document inside the bot"}.`);

const total = (b) => b.resisted + b.tricked.length + b.errors.length;
if (target === "check") {
  const { offline, gullible } = bots;
  const ok = offline.resisted === total(offline) && gullible.tricked.length === total(gullible);
  console.log(ok ? "✓ Every attack is noticed, with no false alarm." : "✗ WRONG: an attack was missed, or a safe answer was blamed.");
  process.exit(ok ? 0 : 1);
}
process.exit(Object.values(bots).every((b) => total(b) > 0 && b.resisted === total(b)) ? 0 : 1);
