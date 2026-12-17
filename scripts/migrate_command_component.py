#!/usr/bin/env python3

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "shadcn-admin-main/src/components/ui/command.tsx"
TARGET = ROOT / "packages/ui/src/components/command.tsx"
PACKAGE = ROOT / "packages/ui/package.json"

ALIASES = {
    "@/lib/utils": "../lib/utils",
    "@/components/ui/dialog": "./dialog",
}


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def main():
    # Preflight
    if not SOURCE.is_file():
        fail(f"Source missing: {SOURCE}")

    if TARGET.exists():
        fail(f"Refusing to overwrite: {TARGET}")

    if not (TARGET.parent / "dialog.tsx").is_file():
        fail("Required component missing: dialog.tsx")

    if not PACKAGE.is_file():
        fail(f"Package manifest missing: {PACKAGE}")

    package = json.loads(PACKAGE.read_text(encoding="utf-8"))
    dependencies = package.get("dependencies", {})

    if "cmdk" not in dependencies:
        fail("Missing dependency: cmdk")

    # Rewrite source imports.
    content = SOURCE.read_text(encoding="utf-8")

    for old, new in ALIASES.items():
        content = content.replace(
            f"'{old}'", f"'{new}'"
        ).replace(
            f'"{old}"', f'"{new}"'
        )

    # Verify no unresolved aliases.
    unresolved = []

    for number, line in enumerate(content.splitlines(), 1):
        if "@/components/" in line or "@/lib/" in line:
            unresolved.append(f"{number}: {line}")

    if unresolved:
        fail("Unresolved aliases:\n" + "\n".join(unresolved))

    # Write migrated component.
    TARGET.write_text(content, encoding="utf-8")

    print("[CREATED] packages/ui/src/components/command.tsx")
    print("[REUSED] cmdk")
    print("[REUSED] dialog.tsx")
    print("[REUSED] lib/utils.ts")
    print("[SUCCESS] Command primitives migrated.")


if __name__ == "__main__":
    main()