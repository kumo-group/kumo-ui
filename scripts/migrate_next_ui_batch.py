
#!/usr/bin/env python3
"""Migrate the next shared UI batch into @kumo/ui."""

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "shadcn-admin-main" / "src"
TARGET = ROOT / "packages" / "ui" / "src"
PACKAGE_FILE = ROOT / "packages" / "ui" / "package.json"
LOCK_FILE = ROOT / "pnpm-lock.yaml"

MIGRATIONS = [
    ("hooks/use-dialog-state.tsx", "hooks/use-dialog-state.tsx"),
    ("hooks/use-mobile.tsx", "hooks/use-mobile.tsx"),
    ("lib/cookies.ts", "lib/cookies.ts"),
    ("components/ui/input-otp.tsx", "components/input-otp.tsx"),
]


def fail(message):
    print(f"ERROR: {message}")
    return 1


def find_locked_version(lock_text, package_name):
    pattern = re.compile(
        rf"(?m)^\s{{2,}}/?{re.escape(package_name)}@"
        r"(?P<version>[^:\s()]+):\s*$"
    )
    versions = sorted(set(pattern.findall(lock_text)))
    return versions[0] if len(versions) == 1 else None


def main():
    # Preflight: required files.
    required = [SOURCE / src for src, _ in MIGRATIONS]
    required += [PACKAGE_FILE, LOCK_FILE]

    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        return fail("Missing required files:\n" + "\n".join(missing))

    # Preflight: package metadata.
    try:
        package = json.loads(PACKAGE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return fail(f"Cannot read package.json: {exc}")

    dependencies = package.setdefault("dependencies", {})
    if not isinstance(dependencies, dict):
        return fail("package.json dependencies must be an object")

    if "input-otp" in dependencies:
        input_otp_version = dependencies["input-otp"]
    else:
        lock_text = LOCK_FILE.read_text(encoding="utf-8")
        locked_version = find_locked_version(lock_text, "input-otp")
        if not locked_version:
            return fail(
                "Cannot identify a unique input-otp version in pnpm-lock.yaml. "
                "No files were changed."
            )
        input_otp_version = f"^{locked_version}"

    # Preflight: destination conflicts.
    conflicts = []
    for _, dst in MIGRATIONS:
        target_path = TARGET / dst
        if target_path.exists():
            conflicts.append(str(target_path))

    if conflicts:
        return fail(
            "Refusing to overwrite existing targets:\n"
            + "\n".join(conflicts)
            + "\nNo files were changed."
        )

    # Read and prepare all source files before writing anything.
    prepared = []
    for src, dst in MIGRATIONS:
        source_path = SOURCE / src
        try:
            content = source_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            return fail(f"Cannot read {source_path}: {exc}")

        if src == "components/ui/input-otp.tsx":
            old_import = "from '@/lib/utils'"
            new_import = "from '../lib/utils'"
            if old_import not in content:
                return fail(
                    "Expected utils import not found in input-otp.tsx. "
                    "No files were changed."
                )
            content = content.replace(old_import, new_import)

        prepared.append((TARGET / dst, content))

    # Prepare package.json update.
    if "input-otp" not in dependencies:
        dependencies["input-otp"] = input_otp_version

    package_text = json.dumps(
        package, ensure_ascii=False, indent=2
    ) + "\n"

    # Create destination directories and write files.
    written = []
    try:
        for destination, content in prepared:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content, encoding="utf-8")
            written.append(destination)

        PACKAGE_FILE.write_text(package_text, encoding="utf-8")
    except OSError as exc:
        for path in written:
            path.unlink(missing_ok=True)
        return fail(f"Write failed: {exc}")

    print("Migration completed:")
    for path in written:
        print(f"  {path.relative_to(ROOT)}")

    print(f"  package.json: input-otp = {input_otp_version}")
    print("\nNext: run pnpm install to update the lockfile.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

