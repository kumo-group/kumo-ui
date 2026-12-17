
#!/usr/bin/env python3
"""Migrate @fumadocs/language to docs-language."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/language"
TARGET = ROOT / "packages/docs-language"
LOG = ROOT / "1.txt"

EXPECTED_FILE_COUNT = 84

PACKAGE_MAP = {
    "@fumadocs/language": "docs-language",
    "@fumadocs/ai-chat": "docs-ai-chat",
    "@fumadocs/asyncapi": "docs-asyncapi",
    "@fumadocs/graphql": "docs-graphql",
    "@fumadocs/story": "docs-story",
    "fumadocs-core": "docs-core",
    "fumadocs-openapi": "docs-openapi",
    "fumadocs-ui": "docs-ui",
    "tsconfig": "docs-tsconfig",
}

CONSUMER_FILES = {
    "packages/docs-cli/src/features/docs/index.ts": 1,
    "packages/docs-cli/src/features/docs/templates.ts": 1,
}

log_file = None
source_snapshot = {}


def log(message=""):
    print(message)
    if log_file:
        log_file.write(message + "\n")
        log_file.flush()


def section(title):
    log()
    log("=" * 80)
    log(title)
    log("=" * 80)


def fail(message):
    raise RuntimeError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_text(path):
    return path.read_text(encoding="utf-8")


def inventory(directory):
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def transform_manifest(source):
    result = json.loads(json.dumps(source))

    if result.get("name") != "@fumadocs/language":
        fail(f"Unexpected package name: {result.get('name')!r}")

    result["name"] = "docs-language"

    for section_name in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = result.get(section_name)
        if not isinstance(dependencies, dict):
            continue

        migrated = {}
        for name, version in dependencies.items():
            new_name = PACKAGE_MAP.get(name, name)
            if new_name in migrated:
                fail(f"Dependency key collision: {section_name}.{new_name}")
            migrated[new_name] = version

        result[section_name] = migrated

    metadata = result.get("peerDependenciesMeta")
    if isinstance(metadata, dict):
        migrated = {}
        for name, value in metadata.items():
            new_name = PACKAGE_MAP.get(name, name)
            if new_name in migrated:
                fail(f"peerDependenciesMeta key collision: {new_name}")
            migrated[new_name] = value
        result["peerDependenciesMeta"] = migrated

    return result


def transform_tsconfig(source):
    result = json.loads(json.dumps(source))

    if result.get("extends") != "tsconfig/base.json":
        fail(f"Unexpected tsconfig extends: {result.get('extends')!r}")

    result["extends"] = "docs-tsconfig/base.json"
    return result


def expected_content(relative, source_bytes):
    if relative == "package.json":
        data = json.loads(source_bytes.decode("utf-8"))
        return (
            json.dumps(
                transform_manifest(data),
                ensure_ascii=False,
                indent=2,
            ) + "\n"
        ).encode("utf-8")

    if relative == "tsconfig.json":
        data = json.loads(source_bytes.decode("utf-8"))
        return (
            json.dumps(
                transform_tsconfig(data),
                ensure_ascii=False,
                indent=2,
            ) + "\n"
        ).encode("utf-8")

    if relative == "CHANGELOG.md":
        return source_bytes.replace(
            b"@fumadocs/language",
            b"docs-language",
        )

    return source_bytes


def check_source():
    global source_snapshot

    if not SOURCE.is_dir():
        fail(f"Source package does not exist: {SOURCE}")

    files = inventory(SOURCE)

    if len(files) != EXPECTED_FILE_COUNT:
        fail(
            f"Unexpected upstream inventory count: "
            f"{len(files)}, expected {EXPECTED_FILE_COUNT}"
        )

    source_snapshot = {
        relative: (SOURCE / relative).read_bytes()
        for relative in files
    }

    log(f"Upstream inventory PASS ({len(files)} files)")
    return files


def prepare_target(files):
    if not TARGET.exists():
        log("Target directory does not exist; copying upstream package")
        shutil.copytree(SOURCE, TARGET)
        return

    log("Target directory exists; checking for safe reuse")

    target_files = inventory(TARGET)

    extra = target_files - files
    if extra:
        fail(
            "Unexpected files in target; refusing to overwrite: "
            + ", ".join(sorted(extra))
        )

    for relative in target_files:
        current = (TARGET / relative).read_bytes()
        original = source_snapshot[relative]
        expected = expected_content(relative, original)

        if current not in (original, expected):
            fail(f"Unexpected target modification: {relative}")

    log("Existing target contents are safe to reuse")


def apply_package(files):
    for relative in sorted(files):
        source_bytes = source_snapshot[relative]
        expected = expected_content(relative, source_bytes)
        target_path = TARGET / relative

        current = target_path.read_bytes() if target_path.exists() else None

        if current == expected:
            continue

        if current not in (None, source_bytes):
            fail(f"Refusing to overwrite target file: {relative}")

        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(expected)

    log("Package files copied and migrated")


def migrate_consumers():
    for relative, expected_count in CONSUMER_FILES.items():
        path = ROOT / relative

        if not path.is_file():
            fail(f"Required consumer file is missing: {relative}")

        original = read_text(path)
        old = "@fumadocs/language"
        new = "docs-language"

        old_count = original.count(old)
        new_count = original.count(new)

        if old_count == expected_count and new_count == 0:
            path.write_text(
                original.replace(old, new),
                encoding="utf-8",
            )
            log(f"Updated consumer reference: {relative}")
        elif old_count == 0 and new_count == expected_count:
            log(f"Consumer reference already migrated: {relative}")
        else:
            fail(
                f"Unexpected consumer reference count in {relative}: "
                f"old={old_count}, new={new_count}, "
                f"expected={expected_count}"
            )


def verify_inventory(files):
    actual = inventory(TARGET)

    if actual != files:
        missing = files - actual
        extra = actual - files
        fail(
            f"Target inventory mismatch; missing={sorted(missing)}, "
            f"extra={sorted(extra)}"
        )

    for relative in files:
        actual_bytes = (TARGET / relative).read_bytes()
        expected = expected_content(relative, source_snapshot[relative])

        if actual_bytes != expected:
            fail(f"Target content mismatch: {relative}")

    log(f"File inventory and expected contents PASS ({len(actual)} files)")


def verify_manifest():
    source = read_json(SOURCE / "package.json")
    target = read_json(TARGET / "package.json")
    expected = transform_manifest(source)

    if target != expected:
        fail("Migrated package.json differs from expected metadata")

    if target["name"] != "docs-language":
        fail("Package identity is incorrect")

    for section_name in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        source_deps = source.get(section_name, {})
        target_deps = target.get(section_name, {})

        for old_name, new_name in PACKAGE_MAP.items():
            if old_name in target_deps:
                fail(f"Old dependency remains: {section_name}.{old_name}")

            if old_name in source_deps and new_name not in target_deps:
                fail(f"Migrated dependency missing: {section_name}.{new_name}")

    source_meta = source.get("peerDependenciesMeta", {})
    target_meta = target.get("peerDependenciesMeta", {})

    for old_name, new_name in PACKAGE_MAP.items():
        if old_name in target_meta:
            fail(f"Old peerDependenciesMeta key remains: {old_name}")

        if old_name in source_meta and new_name not in target_meta:
            fail(f"Migrated peerDependenciesMeta key missing: {new_name}")

    if target.get("exports") != source.get("exports"):
        fail("Package exports changed unexpectedly")

    log("Package identity, exports and dependency metadata PASS")


def verify_tsconfig():
    source = read_json(SOURCE / "tsconfig.json")
    target = read_json(TARGET / "tsconfig.json")

    if target != transform_tsconfig(source):
        fail("Migrated tsconfig does not match expected configuration")

    if target.get("extends") != "docs-tsconfig/base.json":
        fail("tsconfig base path was not migrated")

    log("TypeScript configuration PASS")


def verify_changelog():
    source = source_snapshot["CHANGELOG.md"]
    expected = source.replace(
        b"@fumadocs/language",
        b"docs-language",
    )
    actual = (TARGET / "CHANGELOG.md").read_bytes()

    if actual != expected:
        fail("CHANGELOG migration differs from expected content")

    log("CHANGELOG self-package references PASS")


def verify_consumers():
    for relative, expected_count in CONSUMER_FILES.items():
        content = read_text(ROOT / relative)

        if "@fumadocs/language" in content:
            fail(f"Old consumer reference remains: {relative}")

        if content.count("docs-language") != expected_count:
            fail(f"Unexpected migrated reference count: {relative}")

    log("docs-cli consumer references PASS")


def verify_upstream():
    for relative, original in source_snapshot.items():
        if (SOURCE / relative).read_bytes() != original:
            fail(f"Upstream source was modified: {relative}")

    log("Unmodified upstream files PASS")


def update_lockfile():
    section("[6/6] Updating pnpm lockfile")

    command = ["pnpm", "install", "--lockfile-only"]
    log("$ " + " ".join(command))

    result = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    for line in result.stdout.splitlines():
        log(line)

    if result.returncode != 0:
        fail(
            f"pnpm install --lockfile-only failed "
            f"with exit code {result.returncode}"
        )

    log("pnpm install --lockfile-only PASS")

    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.is_file():
        fail("pnpm-lock.yaml is missing")

    content = read_text(lockfile)

    if not re.search(r"(?m)^  packages/docs-language:\s*$", content):
        fail("docs-language lockfile importer is missing")

    log("docs-language lockfile importer PASS")


def main():
    global log_file

    log_file = LOG.open("w", encoding="utf-8")

    try:
        log("=" * 80)
        log("Migration: @fumadocs/language -> docs-language")
        log(f"Started: {datetime.now().astimezone().isoformat()}")
        log(f"Repository: {ROOT}")
        log(f"Source: {SOURCE}")
        log(f"Target: {TARGET}")
        log("=" * 80)

        section("[1/6] Checking upstream inventory")
        files = check_source()

        section("[2/6] Preparing expected package contents")
        for relative in sorted(files):
            if relative in ("package.json", "tsconfig.json", "CHANGELOG.md"):
                log(f"  {relative}: migration rules prepared")
        log(f"Expected package contents prepared ({len(files)} files)")

        section("[3/6] Preparing target package")
        prepare_target(files)

        section("[4/6] Applying migration")
        apply_package(files)
        migrate_consumers()

        section("[5/6] Verifying migration")
        verify_inventory(files)
        verify_manifest()
        verify_tsconfig()
        verify_changelog()
        verify_consumers()
        verify_upstream()

        update_lockfile()

        section("MIGRATION SUCCESS")
        log("SUCCESS: @fumadocs/language -> docs-language")

    except Exception as exc:
        log()
        log(f"MIGRATION FAILED: {exc}")
        sys.exit(1)

    finally:
        if log_file:
            log_file.close()


if __name__ == "__main__":
    main()
