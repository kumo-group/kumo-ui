
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "packages/ui/scripts/finish-build.mjs"
LOG = ROOT / "1.txt"

OLD = '''for (const file of [
  "dist/components/command-menu.d.ts",
  "dist/components/config-drawer.js",
  "dist/components/config-drawer.d.ts",
  "dist/components/command-menu.js",
]) {
  const content = await readFile(file, "utf8");
  if (!content.includes("CommandMenu")) {
    throw new Error(`CommandMenu export missing in ${file}`);
  }
}'''

NEW = '''const exportChecks = [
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
}'''

def main():
    logs = []

    if not TARGET.is_file():
        logs.append(f"FAIL: missing file: {TARGET}")
    else:
        content = TARGET.read_text(encoding="utf-8")

        if NEW in content:
            logs.append("PASS: export checks already corrected")
        elif OLD not in content:
            logs.append("FAIL: expected source block not found; no changes made")
        else:
            TARGET.write_text(
                content.replace(OLD, NEW, 1),
                encoding="utf-8",
            )
            logs.append("PASS: CommandMenu export checks corrected")
            logs.append("PASS: ConfigDrawer export checks corrected")

    LOG.write_text("\n".join(logs) + "\n", encoding="utf-8")
    print("\n".join(logs))

    if any(line.startswith("FAIL:") for line in logs):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
