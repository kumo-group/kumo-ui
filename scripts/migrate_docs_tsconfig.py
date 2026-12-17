
#!/usr/bin/env python3
"""Migrate Fumadocs docs-tsconfig package into the Kumo workspace."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/docs-tsconfig"
TARGET = ROOT / "packages/docs-tsconfig"
LOG_FILE = ROOT / "1.txt"

EXPECTED_FILES = {
    "package.json",
    "base.json",
    "nextjs.json",
    "react-library.json",
}

EXPECTED_SOURCE_NAME = "docs-tsconfig"
TARGET_NAME = "docs-tsconfig"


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

    actual = {p.name for p in SOURCE.iterdir() if p.is_file()}
    if actual != EXPECTED_FILES:
        raise MigrationError(
            f"Unexpected source files.\n"
            f"Expected: {sorted(EXPECTED_FILES)}\n"
            f"Actual:   {sorted(actual)}"
        )

    manifest = json.loads(
        (SOURCE / "package.json").read_text(encoding="utf-8")
    )

    if manifest.get("name") != EXPECTED_SOURCE_NAME:
        raise MigrationError(
            f"Unexpected source package name: {manifest.get('name')}"
        )

    if not manifest.get("private"):
        raise MigrationError("Expected the upstream package to be private.")

    return manifest


def migrate() -> None:
    LOG_FILE.write_text(
        f"Migration: docs-tsconfig -> {TARGET_NAME}\n"
        f"Started: {datetime.now().astimezone().isoformat()}\n"
        f"Repository: {ROOT}\n\n",
        encoding="utf-8",
    )

    log("[1/5] Checking source package")
    manifest = check_source()

    if TARGET.exists():
        raise MigrationError(
            f"Target already exists; refusing to overwrite: {TARGET}"
        )

    workspace_file = ROOT / "pnpm-workspace.yaml"
    workspace_config = workspace_file.read_text(encoding="utf-8")

    if '"packages/*"' not in workspace_config:
        raise MigrationError(
            "Kumo workspace does not include packages/*; "
            "refusing to modify workspace configuration automatically."
        )

    log("[2/5] Copying upstream package")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE, TARGET)

    log("[3/5] Updating package name")
    manifest["name"] = TARGET_NAME
    (TARGET / "package.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    log("[4/5] Updating pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])

    log("[5/5] Verifying migration")

    migrated_manifest = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )
    if migrated_manifest.get("name") != TARGET_NAME:
        raise MigrationError("Migrated package name verification failed.")

    for filename in EXPECTED_FILES - {"package.json"}:
        if sha256(SOURCE / filename) != sha256(TARGET / filename):
            raise MigrationError(f"File content mismatch: {filename}")

    # Confirm that pnpm recognizes the package as a workspace member.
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
