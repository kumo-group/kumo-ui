#!/usr/bin/env python3

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "shadcn-admin-main"
TARGET = ROOT / "packages/ui"

SOURCE_FILE = SOURCE / "src/components/ui/form.tsx"
TARGET_FILE = TARGET / "src/components/form.tsx"
PACKAGE_FILE = TARGET / "package.json"

DEPENDENCIES = {
    "react-hook-form": "^7.72.1",
    "@radix-ui/react-label": "^2.1.8",
}


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def main():
    if not SOURCE_FILE.is_file():
        fail(f"Missing source: {SOURCE_FILE}")

    if not PACKAGE_FILE.is_file():
        fail(f"Missing package.json: {PACKAGE_FILE}")

    if TARGET_FILE.exists():
        fail(f"Target already exists: {TARGET_FILE}")

    source_package = json.loads(
        (SOURCE / "package.json").read_text()
    )
    target_package = json.loads(PACKAGE_FILE.read_text())

    source_deps = {
        **source_package.get("devDependencies", {}),
        **source_package.get("dependencies", {}),
    }

    target_deps = target_package.setdefault("dependencies", {})

    for name, expected_version in DEPENDENCIES.items():
        source_version = source_deps.get(name)
        if not source_version:
            fail(f"Source package.json missing dependency: {name}")

        if source_version != expected_version:
            fail(
                f"{name} version differs from inspected source: "
                f"expected {expected_version}, got {source_version}"
            )

        existing = target_deps.get(name)
        if existing and existing != source_version:
            fail(
                f"Target has conflicting {name}: {existing}"
            )

    content = SOURCE_FILE.read_text()

    replacements = {
        "from '@/lib/utils'": 'from "../lib/utils"',
        "from '@/components/ui/label'": 'from "./label"',
    }

    for old, new in replacements.items():
        if old not in content:
            fail(f"Expected import not found: {old}")
        content = content.replace(old, new)

    for name, version in DEPENDENCIES.items():
        target_deps[name] = version

    package_content = json.dumps(
        target_package,
        ensure_ascii=False,
        indent=2,
    ) + "\n"

    TARGET_FILE.parent.mkdir(parents=True, exist_ok=True)

    try:
        TARGET_FILE.write_text(content)
        PACKAGE_FILE.write_text(package_content)
    except Exception as exc:
        TARGET_FILE.unlink(missing_ok=True)
        fail(f"Migration failed: {exc}")

    print("Form component migrated:")
    print(f"  {TARGET_FILE.relative_to(ROOT)}")
    for name, version in DEPENDENCIES.items():
        print(f"  {name}: {version}")


if __name__ == "__main__":
    main()