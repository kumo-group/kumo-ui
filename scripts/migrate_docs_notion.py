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
SOURCE = ROOT / "fumadocs-dev/packages/notion"
TARGET = ROOT / "packages/docs-notion"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/notion"
NEW_NAME = "docs-notion"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "css/preset.css",
    "package.json",
    "src/blocks.ts",
    "src/client.ts",
    "src/colors.ts",
    "src/components/collapsible.tsx",
    "src/components/link-card.tsx",
    "src/components/media.tsx",
    "src/components/meeting-notes.tsx",
    "src/components/table.tsx",
    "src/file.ts",
    "src/index.ts",
    "src/press.tsx",
    "src/renderer.tsx",
    "src/rich-text.tsx",
    "src/source.ts",
    "src/tabs.tsx",
    "src/url.ts",
    "test/file.test.ts",
    "test/fixtures.ts",
    "test/press.test.ts",
    "test/renderer.test.tsx",
    "test/source.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

CORE_REFERENCES = {
    "src/blocks.ts": 1,
    "src/press.tsx": 2,
    "src/renderer.tsx": 1,
    "src/source.ts": 2,
}

UI_REFERENCES = {
    "src/client.ts": 2,
    "src/colors.ts": 1,
    "src/components/link-card.tsx": 1,
    "src/renderer.tsx": 4,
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


def transform_package(original: str) -> str:
    manifest = json.loads(original)

    if manifest.get("name") != OLD_NAME:
        fail(f"Unexpected package name: {manifest.get('name')}")

    manifest["name"] = NEW_NAME

    mapping = {
        "fumadocs-core": "docs-core",
        "fumadocs-ui": "docs-ui",
        "tsconfig": "docs-tsconfig",
    }

    for section in ("devDependencies", "dependencies", "peerDependencies"):
        deps = manifest.get(section, {})

        for old, new in mapping.items():
            if old not in deps:
                continue
            if new in deps:
                fail(f"Both old and new dependencies exist: {section}.{new}")
            deps[new] = deps.pop(old)

    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def transform_tsconfig(original: str) -> str:
    config = json.loads(original)

    if config.get("extends") != "tsconfig/react-library.json":
        fail(f"Unexpected tsconfig extends: {config.get('extends')}")

    config["extends"] = "docs-tsconfig/react-library.json"
    return json.dumps(config, ensure_ascii=False, indent=2) + "\n"


def transform_tsdown(original: str) -> str:
    old = "../shared/vendor-plugin.ts"
    new = "../../fumadocs-dev/packages/shared/vendor-plugin.ts"

    if original.count(old) != 1:
        fail("Unexpected vendor-plugin reference count in tsdown.config.ts")

    return original.replace(old, new, 1)


def transform_source(relative: str, original: str) -> str:
    text = original

    core_count = CORE_REFERENCES.get(relative, 0)
    actual_core = text.count("fumadocs-core")

    if actual_core != core_count:
        fail(
            f"Unexpected fumadocs-core reference count in {relative}: "
            f"expected={core_count}, actual={actual_core}"
        )

    if core_count:
        text = text.replace("fumadocs-core", "docs-core")

    ui_count = UI_REFERENCES.get(relative, 0)
    actual_ui = text.count("fumadocs-ui")

    if actual_ui != ui_count:
        fail(
            f"Unexpected fumadocs-ui reference count in {relative}: "
            f"expected={ui_count}, actual={actual_ui}"
        )

    if ui_count:
        text = text.replace("fumadocs-ui", "docs-ui")

    return text


def expected_content(relative: str, original: str) -> str:
    if relative == "package.json":
        return transform_package(original)

    if relative == "tsconfig.json":
        return transform_tsconfig(original)

    if relative == "tsdown.config.ts":
        return transform_tsdown(original)

    if relative.startswith("src/"):
        return transform_source(relative, original)

    return original


def build_expected_map() -> dict[str, str]:
    expected = {}

    for relative in sorted(EXPECTED_FILES):
        path = SOURCE / relative
        original = path.read_text(encoding="utf-8")
        migrated = expected_content(relative, original)

        expected[relative] = hashlib.sha256(
            migrated.encode("utf-8")
        ).hexdigest()

    return expected


def verify_target(expected: dict[str, str]) -> None:
    actual = file_map(TARGET)

    if set(actual) != set(expected):
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        fail(f"File inventory mismatch: missing={missing}, extra={extra}")

    for relative, digest in expected.items():
        if actual[relative] != digest:
            fail(f"Unexpected migrated file content: {relative}")


def migrate(expected: dict[str, str]) -> None:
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
        fail(f"Unexpected upstream package identity: {manifest.get('name')}")

    log(f"Upstream files: {len(source_files)}")

    if TARGET.exists():
        log("[2/4] Target exists; verifying existing migration")
        verify_target(expected)
        log("Existing target matches expected migration: PASS")
        return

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

    for section in ("devDependencies", "dependencies", "peerDependencies"):
        deps = manifest.get(section, {})
        for old in ("fumadocs-core", "fumadocs-ui", "tsconfig"):
            if old in deps:
                fail(f"Old dependency remains: {section}.{old}")

    tsconfig = read_json(TARGET / "tsconfig.json")
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        fail("TypeScript configuration verification failed")

    for relative in CORE_REFERENCES:
        content = (TARGET / relative).read_text(encoding="utf-8")
        if "fumadocs-core" in content:
            fail(f"Old Core reference remains: {relative}")

    for relative in UI_REFERENCES:
        content = (TARGET / relative).read_text(encoding="utf-8")
        if "fumadocs-ui" in content:
            fail(f"Old UI reference remains: {relative}")

    tsdown = (TARGET / "tsdown.config.ts").read_text(encoding="utf-8")
    if "../shared/vendor-plugin.ts" in tsdown:
        fail("Old shared vendor plugin path remains")

    log("File inventory: PASS")
    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Core references: PASS")
    log("UI references: PASS")
    log("Shared build helper path: PASS")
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

    expected = build_expected_map()
    migrate(expected)
    update_lockfile()

    log("Migration result: SUCCESS")
    log("Source: fumadocs-dev/packages/notion")
    log("Target: packages/docs-notion")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("Migration result: FAILED")
        log(f"ERROR: {exc}")
        sys.exit(1)