#!/usr/bin/env python3

from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "shadcn-admin-main/src"
PACKAGE = ROOT / "packages/ui/package.json"

print("=" * 80)
print("COMMAND MENU SOURCE INVENTORY")
print("=" * 80)

candidates = []

for path in SOURCE.rglob("*"):
    if not path.is_file():
        continue

    if path.suffix not in (".tsx", ".ts"):
        continue

    if "command" in path.name.lower():
        candidates.append(path)

if not candidates:
    print("[NOT FOUND] No command-related source files.")
else:
    for path in sorted(candidates):
        relative = path.relative_to(ROOT)
        target = ROOT / "packages/ui/src" / path.relative_to(SOURCE)

        print("\n" + "=" * 80)
        print(f"SOURCE: {relative}")
        print(f"TARGET: {target.relative_to(ROOT)}")
        print(f"TARGET STATUS: {'EXISTS' if target.exists() else 'NOT EXISTS'}")
        print("=" * 80)

        content = path.read_text(encoding="utf-8")

        print("\n--- IMPORTS ---")
        for line in content.splitlines():
            if re.match(r"\s*import\s", line):
                print(line)

        print("\n--- FULL SOURCE ---")
        print(content)

print("\n" + "=" * 80)
print("DEPENDENCIES")
print("=" * 80)

for package_file in [
    ROOT / "shadcn-admin-main/package.json",
    PACKAGE,
]:
    if not package_file.is_file():
        continue

    data = json.loads(package_file.read_text())
    deps = {
        **data.get("dependencies", {}),
        **data.get("devDependencies", {}),
    }

    print(f"\n{package_file.relative_to(ROOT)}")

    for name, version in sorted(deps.items()):
        if any(key in name.lower() for key in (
            "command", "cmdk", "radix", "router",
            "navigation", "lucide",
        )):
            print(f"  {name}: {version}")

print("\n[INSPECTION COMPLETE]")