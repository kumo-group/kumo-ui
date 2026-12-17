
import { rm, access } from "node:fs/promises";

await rm("dist/styles.js", { force: true });
await rm("dist/styles.js.map", { force: true });

for (const file of [
  "dist/globals.css",
  "dist/components/button.js",
  "dist/components/button.d.ts",
  "dist/components/data-table/index.js",
  "dist/components/data-table/index.d.ts",
  "dist/components/sidebar.js",
  "dist/components/sidebar.d.ts",
]) {
  try {
    await access(file);
  } catch {
    throw new Error(`Missing build output: ${file}`);
  }
}

console.log("@kumo-group/ui: build output validated");
