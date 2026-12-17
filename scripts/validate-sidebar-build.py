#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "packages/ui/scripts/finish-build.mjs"

OLD = '''  "dist/components/data-table/index.d.ts",
'''

NEW = '''  "dist/components/data-table/index.d.ts",
  "dist/components/sidebar.js",
  "dist/components/sidebar.d.ts",
'''

def main():
    if not TARGET.is_file():
        sys.exit(f"File not found: {TARGET}")

    content = TARGET.read_text(encoding="utf-8")

    if '"dist/components/sidebar.js"' in content:
        print("Sidebar build validation already configured.")
        return

    if OLD not in content:
        sys.exit("Could not locate expected insertion point in finish-build.mjs")

    content = content.replace(OLD, NEW, 1)
    TARGET.write_text(content, encoding="utf-8")

    print("Updated packages/ui/scripts/finish-build.mjs")
    print("Added sidebar JS and declaration checks.")

if __name__ == "__main__":
    main()