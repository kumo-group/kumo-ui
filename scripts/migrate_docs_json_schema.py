
#!/usr/bin/env python3
"""Migrate Fumadocs json-schema package into the Kumo workspace."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/json-schema"
TARGET = ROOT / "packages/docs-json-schema"
LOG_FILE = ROOT / "1.txt"

EXPECTED_SOURCE_NAME = "docs-json-schema"
TARGET_NAME = "docs-json-schema"

OLD_PACKAGE_NAME = "docs-json-schema"
NEW_PACKAGE_NAME = "docs-json-schema"

EXCLUDED_DIRS = {
    ".git",
    "node_modules",
    ".turbo",
    ".next",
    "dist",
    "build",
}


class MigrationError(Exception):
    pass


def log(message: str) -> None:
    line = message.rstrip()
    print(line)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(command: list[str]) -> str:
    log("$ " + " ".join(command))

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.stdout:
        for line in result.stdout.splitlines():
            log(line)

    if result.returncode != 0:
        raise MigrationError(
            f"Command failed ({result.returncode}): {' '.join(command)}"
        )

    return result.stdout


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_source() -> dict:
    if not SOURCE.is_dir():
        raise MigrationError(f"Source directory does not exist: {SOURCE}")

    manifest_path = SOURCE / "package.json"
    if not manifest_path.is_file():
        raise MigrationError(f"Missing package.json: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("name") != EXPECTED_SOURCE_NAME:
        raise MigrationError(
            f"Unexpected source package name: {manifest.get('name')}"
        )

    if TARGET.exists():
        raise MigrationError(
            f"Target already exists; refusing to overwrite: {TARGET}"
        )

    workspace_file = ROOT / "pnpm-workspace.yaml"
    if not workspace_file.is_file():
        raise MigrationError("pnpm-workspace.yaml does not exist.")

    workspace_config = workspace_file.read_text(encoding="utf-8")
    if '"packages/*"' not in workspace_config:
        raise MigrationError(
            "Kumo workspace does not include packages/*; "
            "refusing to modify workspace configuration automatically."
        )

    return manifest


def update_target_manifest() -> None:
    path = TARGET / "package.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))

    manifest["name"] = TARGET_NAME

    # The first package has already been migrated.
    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = manifest.get(section)
        if not isinstance(dependencies, dict):
            continue

        if "docs-tsconfig" in dependencies:
            if "docs-tsconfig" in dependencies:
                raise MigrationError(
                    f"Both docs-tsconfig and docs-tsconfig exist in {section}."
                )

            dependencies["docs-tsconfig"] = dependencies.pop("docs-tsconfig")

    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def update_target_tsconfig() -> None:
    path = TARGET / "tsconfig.json"
    if not path.is_file():
        raise MigrationError("Source package tsconfig.json is missing.")

    content = path.read_text(encoding="utf-8")
    updated = content.replace(
        '"docs-tsconfig/base.json"',
        '"docs-tsconfig/base.json"',
    )

    if updated == content and '"docs-tsconfig/base.json"' in content:
        raise MigrationError("Failed to update docs-tsconfig reference.")

    path.write_text(updated, encoding="utf-8")


def update_repository_references() -> int:
    changed = 0

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue

        relative = path.relative_to(ROOT)

        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue

        if relative.parts[:2] == ("fumadocs-dev", "packages"):
            # Preserve the upstream source tree.
            continue

        if relative == Path("pnpm-lock.yaml"):
            # pnpm regenerates this file.
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        updated = content.replace(OLD_PACKAGE_NAME, NEW_PACKAGE_NAME)

        if updated != content:
            path.write_text(updated, encoding="utf-8")
            changed += 1
            log(f"Updated reference: {relative}")

    return changed


def verify_package() -> None:
    source_files = {
        p.relative_to(SOURCE)
        for p in SOURCE.rglob("*")
        if p.is_file()
    }
    target_files = {
        p.relative_to(TARGET)
        for p in TARGET.rglob("*")
        if p.is_file()
    }

    if source_files != target_files:
        missing = sorted(str(p) for p in source_files - target_files)
        extra = sorted(str(p) for p in target_files - source_files)
        raise MigrationError(
            f"File inventory mismatch.\n"
            f"Missing: {missing}\n"
            f"Extra:   {extra}"
        )

    for relative in sorted(source_files):
        if relative in {
            Path("package.json"),
            Path("tsconfig.json"),
        }:
            continue

        if sha256(SOURCE / relative) != sha256(TARGET / relative):
            raise MigrationError(f"File content mismatch: {relative}")

    manifest = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )

    if manifest.get("name") != TARGET_NAME:
        raise MigrationError("Migrated package name verification failed.")

    if "docs-tsconfig" in manifest.get("devDependencies", {}):
        raise MigrationError("Old docs-tsconfig dependency still exists.")

    if (
        manifest.get("devDependencies", {}).get("docs-tsconfig")
        != "workspace:*"
    ):
        raise MigrationError("docs-tsconfig workspace dependency verification failed.")

    docs-tsconfig = (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    if '"docs-tsconfig/base.json"' not in docs-tsconfig:
        raise MigrationError("docs-tsconfig extends verification failed.")


def migrate() -> None:
    LOG_FILE.write_text(
        f"Migration: {EXPECTED_SOURCE_NAME} -> {TARGET_NAME}\n"
        f"Started: {datetime.now().astimezone().isoformat()}\n"
        f"Repository: {ROOT}\n\n",
        encoding="utf-8",
    )

    log("[1/6] Checking source package and workspace")
    check_source()

    log("[2/6] Copying complete upstream package")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE, TARGET)

    log("[3/6] Updating package identity and internal config")
    update_target_manifest()
    update_target_tsconfig()

    log("[4/6] Updating repository package references")
    changed = update_repository_references()
    log(f"Updated files: {changed}")

    log("[5/6] Updating pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])

    log("[6/6] Verifying migration")
    verify_package()

    output = run([
        "pnpm",
        "--filter",
        TARGET_NAME,
        "exec",
        "node",
        "-e",
        "console.log(require('./package.json').name)",
    ])

    if TARGET_NAME not in output.splitlines():
        raise MigrationError("pnpm workspace recognition verification failed.")

    log("")
    log("Migration successful.")
    log(f"Source preserved: {SOURCE.relative_to(ROOT)}")
    log(f"Target created:   {TARGET.relative_to(ROOT)}")
    log(f"Package name:     {TARGET_NAME}")


if __name__ == "__main__":
    try:
        migrate()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
