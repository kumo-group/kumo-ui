import { access, readFile, rm } from "node:fs/promises";

await rm("dist/styles.js", { force: true });
await rm("dist/styles.js.map", { force: true });

const requiredFiles = [
  "dist/globals.css",
  "dist/components/button.js",
  "dist/components/button.d.ts",
  "dist/components/data-table/index.js",
  "dist/components/data-table/index.d.ts",
  "dist/components/sidebar.js",
  "dist/components/sidebar.d.ts",
  "dist/components/sonner.js",
  "dist/components/sonner.d.ts",
  "dist/components/command-menu.js",
  "dist/components/command-menu.d.ts",
  "dist/components/config-drawer.js",
  "dist/components/config-drawer.d.ts",
];

for (const file of requiredFiles) {
  try {
    await access(file);
  } catch {
    throw new Error(`Missing build output: ${file}`);
  }
}

const exports = [
  "DataTable",
  "DataTablePagination",
  "DataTableColumnHeader",
  "DataTableToolbar",
  "DataTableBulkActions",
  "DataTableFacetedFilter",
  "DataTableViewOptions",
];

for (const file of [
  "dist/components/data-table/index.d.ts",
  "dist/components/data-table/index.js",
]) {
  const content = await readFile(file, "utf8");
  const missing = exports.filter(
    (name) => !new RegExp(`\\b${name}\\b`).test(content),
  );

  if (missing.length) {
    throw new Error(`Invalid exports in ${file}: ${missing.join(", ")}`);
  }
}


const exportChecks = [
  {
    files: [
      "dist/components/command-menu.js",
      "dist/components/command-menu.d.ts",
    ],
    symbol: "CommandMenu",
  },
  {
    files: [
      "dist/components/config-drawer.js",
      "dist/components/config-drawer.d.ts",
    ],
    symbol: "ConfigDrawer",
  },
];

for (const check of exportChecks) {
  for (const file of check.files) {
    const content = await readFile(file, "utf8");
    if (!content.includes(check.symbol)) {
      throw new Error(`${check.symbol} export missing in ${file}`);
    }
  }
}

console.log("@kumo-group/ui: build output validated");
console.log("@kumo-group/ui: DataTable exports validated (6); CommandMenu export validated");
