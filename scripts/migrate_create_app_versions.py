
#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/create-app-versions"
TARGET = ROOT / "packages/docs-create-app-versions"
LOG = ROOT / "1.txt"

SOURCE_NAME = "create-fumadocs-versions"
TARGET_NAME = "docs-create-app-versions"
EXPECTED_FILES = {
    "package.json",
    "CHANGELOG.md",
}
DEPENDENCY_MAP = {
    "fumadocs-core": "docs-core",
    "fumadocs-mdx": "docs-mdx",
    "fumadocs-ui": "docs-ui",
}


class MigrationError(RuntimeError):
    pass


def log(message: str = "") -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def fail(message: str) -> None:
    raise MigrationError(message)


def inventory(directory: Path) -> set[str]:
    if not directory.is_dir():
        fail(f"Directory does not exist: {directory}")

    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        fail(f"Cannot read {path}: {exc}")


def prepare_expected(source_snapshot: dict[str, bytes]) -> dict[str, bytes]:
    expected = dict(source_snapshot)

    package = json.loads(
        source_snapshot["package.json"].decode("utf-8")
    )

    if package.get("name") != SOURCE_NAME:
        fail(
            "Unexpected source package name: "
            f"{package.get('name')!r}"
        )

    if package.get("private") is not True:
        fail("Source package is no longer private; stop for review")

    package["name"] = TARGET_NAME

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = package.get(section)
        if not isinstance(dependencies, dict):
            continue

        for old_name, new_name in DEPENDENCY_MAP.items():
            if old_name in dependencies:
                if new_name in dependencies:
                    fail(
                        f"Both old and new dependency keys exist in "
                        f"{section}: {old_name}, {new_name}"
                    )
                dependencies[new_name] = dependencies.pop(old_name)

    expected["package.json"] = (
        json.dumps(package, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")

    changelog = source_snapshot["CHANGELOG.md"].decode("utf-8")

    if SOURCE_NAME not in changelog:
        fail("Expected package name was not found in CHANGELOG.md")

    changelog = changelog.replace(SOURCE_NAME, TARGET_NAME)
    expected["CHANGELOG.md"] = changelog.encode("utf-8")

    return expected


def prepare_target(expected: dict[str, bytes],
                   source_snapshot: dict[str, bytes]) -> None:
    if not TARGET.exists():
        log("Target directory does not exist; safe to create")
        TARGET.mkdir(parents=True)
        return

    log("Target directory exists; checking for safe reuse")

    actual_files = inventory(TARGET)
    expected_files = set(expected)

    if actual_files != expected_files:
        extra = sorted(actual_files - expected_files)
        missing = sorted(expected_files - actual_files)
        fail(
            "Existing target inventory differs from expected contents. "
            f"Extra={extra}, missing={missing}"
        )

    for relative_path in sorted(expected_files):
        current = read_bytes(TARGET / relative_path)
        allowed = {
            source_snapshot[relative_path],
            expected[relative_path],
        }
        if current not in allowed:
            fail(
                "Existing target file has unexpected modifications: "
                f"{relative_path}"
            )

    log("Existing target contents are safe to reuse")


def apply_migration(expected: dict[str, bytes]) -> None:
    for relative_path, content in expected.items():
        destination = TARGET / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)

        if destination.exists() and destination.read_bytes() == content:
            continue

        destination.write_bytes(content)

    log("Package files copied and migrated")


def verify_inventory(expected: dict[str, bytes]) -> None:
    actual_files = inventory(TARGET)

    if actual_files != set(expected):
        fail("Target file inventory does not match expected inventory")

    for relative_path, expected_content in expected.items():
        actual_content = read_bytes(TARGET / relative_path)
        if actual_content != expected_content:
            fail(f"Unexpected target file content: {relative_path}")

    log(f"File inventory and expected contents PASS ({len(expected)} files)")


def verify_manifest(expected: dict[str, bytes]) -> None:
    package = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )
    expected_package = json.loads(
        expected["package.json"].decode("utf-8")
    )

    if package != expected_package:
        fail("Target package.json differs from expected migrated manifest")

    if package.get("name") != TARGET_NAME:
        fail("Target package name is incorrect")

    if package.get("private") is not True:
        fail("Target package must remain private")

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = package.get(section, {})
        if not isinstance(dependencies, dict):
            continue

        for old_name, new_name in DEPENDENCY_MAP.items():
            if old_name in dependencies:
                fail(
                    f"Old dependency key remains in {section}: {old_name}"
                )
            if new_name in dependencies:
                if dependencies[new_name] != (
                    json.loads(
                        expected["package.json"].decode("utf-8")
                    ).get(section, {}).get(new_name)
                ):
                    fail(f"Dependency value mismatch: {new_name}")

    log("Package identity, private flag and dependency metadata PASS")


def verify_changelog(expected: dict[str, bytes]) -> None:
    actual = read_bytes(TARGET / "CHANGELOG.md")
    if actual != expected["CHANGELOG.md"]:
        fail("CHANGELOG.md does not match expected migration")

    content = actual.decode("utf-8")
    if SOURCE_NAME in content:
        fail("Old package self-reference remains in CHANGELOG.md")

    log("CHANGELOG self-package references PASS")


def verify_consumer() -> None:
    consumer = ROOT / "packages/docs-create-app/src/constants.ts"
    if not consumer.is_file():
        fail(f"Expected migrated consumer does not exist: {consumer}")

    content = consumer.read_text(encoding="utf-8")
    expected_import = "../../docs-create-app-versions/package.json"

    if expected_import not in content:
        fail(
            "docs-create-app consumer does not reference the migrated "
            "package path"
        )

    log("docs-create-app consumer reference PASS")


def verify_upstream(source_snapshot: dict[str, bytes]) -> None:
    for relative_path, original in source_snapshot.items():
        current = read_bytes(SOURCE / relative_path)
        if current != original:
            fail(f"Upstream source was modified: {relative_path}")

    if inventory(SOURCE) != set(source_snapshot):
        fail("Upstream source inventory changed during migration")

    log("Unmodified upstream files PASS")


def run_lockfile_update() -> None:
    command = ["pnpm", "install", "--lockfile-only"]
    log("$ " + " ".join(command))

    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    assert process.stdout is not None
    for line in process.stdout:
        line = line.rstrip("\n")
        log(line)

    return_code = process.wait()
    if return_code != 0:
        fail(
            "pnpm install --lockfile-only failed with exit code "
            f"{return_code}"
        )

    log("pnpm install --lockfile-only PASS")


def verify_lockfile() -> None:
    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.is_file():
        fail("pnpm-lock.yaml does not exist")

    content = lockfile.read_text(encoding="utf-8")
    importer = f"  packages/{TARGET_NAME}:"

    if importer not in content:
        fail(f"Lockfile importer not found: {importer.strip()}")

    log("docs-create-app-versions lockfile importer PASS")


def main() -> int:
    if LOG.exists():
        LOG.unlink()

    log("=" * 80)
    log(f"Migration: {SOURCE_NAME} -> {TARGET_NAME}")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 80)

    try:
        log("\n" + "=" * 80)
        log("[1/6] Checking upstream inventory")
        log("=" * 80)

        source_files = inventory(SOURCE)
        if source_files != EXPECTED_FILES:
            fail(
                "Unexpected upstream inventory. "
                f"Expected={sorted(EXPECTED_FILES)}, "
                f"actual={sorted(source_files)}"
            )

        source_snapshot = {
            relative_path: read_bytes(SOURCE / relative_path)
            for relative_path in sorted(source_files)
        }
        log(f"Upstream inventory PASS ({len(source_files)} files)")

        log("\n" + "=" * 80)
        log("[2/6] Preparing expected package contents")
        log("=" * 80)

        expected = prepare_expected(source_snapshot)
        log("  package.json: migration rules prepared")
        log("  CHANGELOG.md: migration rules prepared")
        log(f"Expected package contents prepared ({len(expected)} files)")

        log("\n" + "=" * 80)
        log("[3/6] Preparing target package")
        log("=" * 80)

        prepare_target(expected, source_snapshot)

        log("\n" + "=" * 80)
        log("[4/6] Applying migration")
        log("=" * 80)

        apply_migration(expected)

        log("\n" + "=" * 80)
        log("[5/6] Verifying migration")
        log("=" * 80)

        verify_inventory(expected)
        verify_manifest(expected)
        verify_changelog(expected)
        verify_consumer()
        verify_upstream(source_snapshot)

        log("\n" + "=" * 80)
        log("[6/6] Updating pnpm lockfile")
        log("=" * 80)

        run_lockfile_update()
        verify_lockfile()

        log("\n" + "=" * 80)
        log("MIGRATION SUCCESS")
        log("=" * 80)
        log(f"SUCCESS: {SOURCE_NAME} -> {TARGET_NAME}")
        return 0

    except Exception as exc:
        log("")
        log("=" * 80)
        log(f"MIGRATION FAILED: {exc}")
        log("=" * 80)
        return 1


EXPECTED_FILES = {
    "package.json",
    "CHANGELOG.md",
}


if __name__ == "__main__":
    sys.exit(main())
