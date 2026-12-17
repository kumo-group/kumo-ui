
#!/usr/bin/env python3
"""Migrate shared UI components and utilities into @kumo/ui."""

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "shadcn-admin-main" / "src"
TARGET = ROOT / "packages" / "ui" / "src"
SOURCE_PACKAGE = ROOT / "shadcn-admin-main" / "package.json"
TARGET_PACKAGE = ROOT / "packages" / "ui" / "package.json"

MIGRATIONS = [
    ("hooks/use-dialog-state.tsx", "hooks/use-dialog-state.tsx"),
    ("hooks/use-mobile.tsx", "hooks/use-mobile.tsx"),
    ("lib/cookies.ts", "lib/cookies.ts"),
    ("components/ui/input-otp.tsx", "components/input-otp.tsx"),
]


def fail(message):
    print(f"ERROR: " + message)
    return 1


def main():
    for path in (SOURCE_PACKAGE, TARGET_PACKAGE):
        if not path.is_file():
            return fail(f"Missing package file: {path}")

    try:
        source_package = json.loads(
            SOURCE_PACKAGE.read_text(encoding="utf-8")
        )
        target_package = json.loads(
            TARGET_PACKAGE.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        return fail(f"Cannot read package.json: {exc}")

    source_deps = source_package.get("dependencies", {})
    target_deps = target_package.setdefault("dependencies", {})

    version = source_deps.get("input-otp")
    if not version:
        return fail("input-otp is not declared in upstream dependencies")

    if "input-otp" in target_deps:
        if target_deps["input-otp"] != version:
            return fail(
                "Target input-otp version differs from upstream: "
                f"{target_deps['input-otp']} != {version}. "
                "Resolve manually; no files changed."
            )

    prepared = []

    for src, dst in MIGRATIONS:
        source_path = SOURCE / src
        target_path = TARGET / dst

        if not source_path.is_file():
            return fail(f"Source file not found: {source_path}")

        if target_path.exists():
            return fail(f"Refusing to overwrite: {target_path}")

        try:
            content = source_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            return fail(f"Cannot read {source_path}: {exc}")

        if src == "components/ui/input-otp.tsx":
            old = "from '@/lib/utils'"
            new = "from '../lib/utils'"

            if old not in content:
                return fail("Expected utils import not found in input-otp.tsx")

            content = content.replace(old, new)

        prepared.append((target_path, content))

    target_deps["input-otp"] = version
    package_text = json.dumps(
        target_package, ensure_ascii=False, indent=2
    ) + "\n"

    written = []

    try:
        for destination, content in prepared:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content, encoding="utf-8")
            written.append(destination)

        TARGET_PACKAGE.write_text(package_text, encoding="utf-8")

    except OSError as exc:
        for path in written:
            path.unlink(missing_ok=True)
        return fail(f"Write failed: {exc}")

    print("Migration completed:")
    for path in written:
        print(f"  {path.relative_to(ROOT)}")

    print(f"  input-otp: {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
