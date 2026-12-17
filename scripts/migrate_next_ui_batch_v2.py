#!/usr/bin/env python3

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "shadcn-admin-main"
TARGET = ROOT / "packages/ui"

FILES = [
    ("hooks/use-dialog-state.tsx", "src/hooks/use-dialog-state.tsx"),
    ("hooks/use-mobile.tsx", "src/hooks/use-mobile.tsx"),
    ("lib/cookies.ts", "src/lib/cookies.ts"),
    ("components/ui/input-otp.tsx", "src/components/input-otp.tsx"),
]

DEPENDENCY = "input-otp"


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def main():
    source_package_file = SOURCE / "package.json"
    target_package_file = TARGET / "package.json"

    if not source_package_file.is_file():
        fail(f"Missing source package.json: {source_package_file}")

    if not target_package_file.is_file():
        fail(f"Missing target package.json: {target_package_file}")

    source_package = json.loads(source_package_file.read_text())
    target_package = json.loads(target_package_file.read_text())

    source_dependencies = source_package.get("dependencies", {})
    source_dev_dependencies = source_package.get("devDependencies", {})

    version = (
        source_dependencies.get(DEPENDENCY)
        or source_dev_dependencies.get(DEPENDENCY)
    )

    if not version:
        fail(f"{DEPENDENCY} is not declared in source package.json")

    target_dependencies = target_package.setdefault("dependencies", {})
    existing_version = target_dependencies.get(DEPENDENCY)

    if existing_version and existing_version != version:
        fail(
            f"Target already declares {DEPENDENCY}={existing_version}, "
            f"but source declares {version}. No files changed."
        )

    prepared = []

    for source_relative, target_relative in FILES:
        source_file = SOURCE / "src" / source_relative
        target_file = TARGET / target_relative

        if not source_file.is_file():
            fail(f"Missing source file: {source_file}")

        if target_file.exists():
            fail(f"Target already exists: {target_file}")

        content = source_file.read_text()

        if source_relative == "components/ui/input-otp.tsx":
            old_imports = [
                'from "@/lib/utils"',
                "from '@/lib/utils'",
            ]

            new_import = 'from "../lib/utils"'

            matched = False
            for old_import in old_imports:
                if old_import in content:
                    content = content.replace(old_import, new_import)
                    matched = True

            if not matched:
                fail("Expected @/lib/utils import not found in input-otp.tsx")

        prepared.append((target_file, content))

    target_dependencies[DEPENDENCY] = version
    package_content = json.dumps(
        target_package,
        ensure_ascii=False,
        indent=2,
    ) + "\n"

    created_files = []

    try:
        for target_file, content in prepared:
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text(content)
            created_files.append(target_file)

        target_package_file.write_text(package_content)

    except Exception as exc:
        for target_file in created_files:
            target_file.unlink(missing_ok=True)

        fail(f"Migration failed; created files rolled back: {exc}")

    print("Migration completed:")
    for target_file, _ in prepared:
        print(f"  {target_file.relative_to(ROOT)}")

    print(f"  package.json: {DEPENDENCY} = {version}")


if __name__ == "__main__":
    main()