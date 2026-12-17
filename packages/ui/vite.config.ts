
import { resolve } from "node:path";
import { readdirSync } from "node:fs";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const root = resolve(import.meta.dirname, "src");

function collectEntries(dir: string, prefix = ""): Record<string, string> {
  const entries: Record<string, string> = {};

  for (const item of readdirSync(dir, { withFileTypes: true })) {
    const relative = prefix ? `${prefix}/${item.name}` : item.name;
    const absolute = resolve(dir, item.name);

    if (item.isDirectory()) {
      Object.assign(entries, collectEntries(absolute, relative));
      continue;
    }

    if (!/\.tsx?$/.test(item.name) || item.name.endsWith(".d.ts")) {
      continue;
    }

    if (relative === "styles/build.ts") {
      continue;
    }

    entries[relative.replace(/\.tsx?$/, "")] = absolute;
  }

  return entries;
}

const entries = collectEntries(root);

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "dist",
    emptyOutDir: true,
    lib: {
      entry: entries,
      formats: ["es"],
      fileName: (_format, entryName) => `${entryName}.js`,
    },
    rollupOptions: {
      external: (id) =>
        !id.startsWith(".") &&
        !id.startsWith("/") &&
        !id.startsWith("\0"),
      output: {
        preserveModules: true,
        preserveModulesRoot: "src",
      },
    },
  },
});
