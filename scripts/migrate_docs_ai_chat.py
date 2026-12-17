#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/ai-chat"
TARGET = ROOT / "packages/docs-ai-chat"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-ai-chat"
NEW_NAME = "docs-ai-chat"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "css/preset.css",
    "package.json",
    "registry/index.ts",
    "src/cn.ts",
    "src/conversation.tsx",
    "src/i18n.ts",
    "src/index.tsx",
    "src/markdown.tsx",
    "test/blocks.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
}

SOURCE_IMPORT_FILES = {
    "src/index.tsx",
    "src/i18n.ts",
    "src/markdown.tsx",
}


def log(message: str = "") -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def fail(message: str) -> None:
    raise RuntimeError(message)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def file_map(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file()
    }


def replace_required(text: str, old: str, new: str, relative: str) -> str:
    count = text.count(old)
    if count == 0:
        fail(f"Expected reference not found in {relative}: {old}")
    return text.replace(old, new)


def expected_content(relative: str, original: str) -> str:
    if relative == "package.json":
        manifest = json.loads(original)

        if manifest.get("name") != OLD_NAME:
            fail(f"Unexpected package name: {manifest.get('name')}")

        manifest["name"] = NEW_NAME

        dependency_mapping = {
            "docs-core": "docs-core",
            "docs-ui": "docs-ui",
            "docs-tsconfig": "docs-tsconfig",
        }

        for section in (
            "dependencies",
            "devDependencies",
            "peerDependencies",
        ):
            dependencies = manifest.get(section, {})
            for old, new in dependency_mapping.items():
                if old in dependencies:
                    if new in dependencies:
                        fail(f"Both old and new dependencies exist: {section}.{old}")
                    dependencies[new] = dependencies.pop(old)

        return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"

    if relative == "tsconfig.json":
        config = json.loads(original)

        if config.get("extends") != "docs-tsconfig/react-library.json":
            fail(f"Unexpected TypeScript inheritance: {config.get('extends')}")

        config["extends"] = "docs-tsconfig/react-library.json"
        return json.dumps(config, ensure_ascii=False, indent=2) + "\n"

    if relative == ".oxlintrc.json":
        config = json.loads(original)
        expected = ["../ui/.oxlintrc.json"]

        if config.get("extends") != expected:
            fail(f"Unexpected oxlint inheritance: {config.get('extends')}")

        config["extends"] = ["../docs-ui/.oxlintrc.json"]
        return json.dumps(config, ensure_ascii=False, indent=2) + "\n"

    if relative == "registry/index.ts":
        text = original

        for old, new in (
            ("'docs-core': null", "'docs-core': null"),
            ("'docs-ui': null", "'docs-ui': null"),
        ):
            if text.count(old) != 1:
                fail(f"Unexpected registry reference count in {relative}: {old}")
            text = text.replace(old, new, 1)

        return text

    if relative == "tsdown.config.ts":
        text = original

        for old, new in (
            (
                "../docs-shared/compile-package-translations.ts",
                "../../fumadocs-dev/packages/docs-shared/compile-package-translations.ts",
            ),
            (
                "../docs-shared/vendor-plugin.ts",
                "../../fumadocs-dev/packages/docs-shared/vendor-plugin.ts",
            ),
        ):
            if text.count(old) != 1:
                fail(f"Unexpected docs-shared build helper reference in {relative}: {old}")
            text = text.replace(old, new, 1)

        return text

    if relative in SOURCE_IMPORT_FILES:
        text = original
        text = replace_required(
            text, "docs-core/", "docs-core/", relative
        )

        if relative in ("src/index.tsx", "src/markdown.tsx"):
            text = replace_required(
                text, "docs-ui/", "docs-ui/", relative
            )

        return text

    return original


def expected_file_map() -> dict[str, str]:
    result = {}

    for relative in sorted(EXPECTED_FILES):
        source_path = SOURCE / relative
        original = source_path.read_text(encoding="utf-8")
        migrated = expected_content(relative, original)
        result[relative] = hashlib.sha256(
            migrated.encode("utf-8")
        ).hexdigest()

    return result


def verify_target(expected: dict[str, str]) -> None:
    actual = file_map(TARGET)

    if set(actual) != set(expected):
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        fail(f"Target file inventory mismatch: missing={missing}, extra={extra}")

    for relative, digest in expected.items():
        if actual[relative] != digest:
            fail(f"Target content differs from expected migration: {relative}")


def migrate(expected: dict[str, str]) -> None:
    if TARGET.exists():
        log("Target already exists; checking whether migration is complete.")
        verify_target(expected)
        log("Existing target matches expected migrated contents: PASS")
        return

    log("[1/4] Checking upstream package")

    if not SOURCE.is_dir():
        fail(f"Upstream package not found: {SOURCE}")

    source_files = file_map(SOURCE)

    if set(source_files) != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - set(source_files))
        extra = sorted(set(source_files) - EXPECTED_FILES)
        fail(f"Upstream file inventory changed: missing={missing}, extra={extra}")

    manifest = read_json(SOURCE / "package.json")
    if manifest.get("name") != OLD_NAME:
        fail(f"Unexpected upstream package name: {manifest.get('name')}")

    log(f"Upstream files: {len(source_files)}")

    log("[2/4] Copying and migrating package")

    shutil.copytree(SOURCE, TARGET)

    for relative in sorted(EXPECTED_FILES):
        source_path = SOURCE / relative
        target_path = TARGET / relative

        original = source_path.read_text(encoding="utf-8")
        migrated = expected_content(relative, original)

        if migrated != original:
            target_path.write_text(migrated, encoding="utf-8")

    log("[3/4] Verifying migration")

    verify_target(expected)

    manifest = read_json(TARGET / "package.json")
    if manifest.get("name") != NEW_NAME:
        fail("Package identity verification failed")

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = manifest.get(section, {})
        for old in ("docs-core", "docs-ui", "docs-tsconfig"):
            if old in dependencies:
                fail(f"Old workspace dependency remains: {section}.{old}")

    docs-tsconfig = read_json(TARGET / "tsconfig.json")
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        fail("TypeScript inheritance verification failed")

    oxlint = read_json(TARGET / ".oxlintrc.json")
    if oxlint.get("extends") != ["../docs-ui/.oxlintrc.json"]:
        fail("Oxlint inheritance verification failed")

    registry = (TARGET / "registry/index.ts").read_text(encoding="utf-8")
    if "'docs-core': null" not in registry:
        fail("Registry docs-core dependency missing")
    if "'docs-ui': null" not in registry:
        fail("Registry docs-ui dependency missing")

    for relative in SOURCE_IMPORT_FILES:
        content = (TARGET / relative).read_text(encoding="utf-8")
        if "docs-core/" in content:
            fail(f"Old core import remains: {relative}")
        if relative in ("src/index.tsx", "src/markdown.tsx"):
            if "docs-ui/" in content:
                fail(f"Old UI import remains: {relative}")

    tsdown = (TARGET / "tsdown.config.ts").read_text(encoding="utf-8")
    if "../docs-shared/" in tsdown:
        fail("Old docs-shared build helper path remains")

    log("File inventory: PASS")
    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Oxlint configuration: PASS")
    log("Core references: PASS")
    log("UI references: PASS")
    log("Registry dependencies: PASS")
    log("Shared build helper paths: PASS")
    log("CHANGELOG preserved: PASS")
    log("Tests and CSS preserved: PASS")
    log("Unmodified upstream files: PASS")


def update_lockfile() -> None:
    log("[4/4] Updating root pnpm lockfile")
    command = ["pnpm", "install", "--lockfile-only"]
    log("$ " + " ".join(command))

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.stdout:
        for line in result.stdout.rstrip().splitlines():
            log(line)

    if result.returncode != 0:
        fail("pnpm install --lockfile-only failed")


def main() -> None:
    log()
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    expected = expected_file_map()
    migrate(expected)
    update_lockfile()

    log("Migration result: SUCCESS")
    log("Source: fumadocs-dev/packages/ai-chat")
    log("Target: packages/docs-ai-chat")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"Migration result: FAILED")
        log(f"ERROR: {exc}")
        sys.exit(1)