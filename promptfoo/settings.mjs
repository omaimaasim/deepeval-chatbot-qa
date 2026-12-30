// Reads the project's .env. Values that are already set in the terminal win.
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

export function loadSettings() {
  const file = fileURLToPath(new URL("../.env", import.meta.url));
  if (existsSync(file)) process.loadEnvFile(file);
}
