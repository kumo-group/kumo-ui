
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import migrate_docs_ui as migration

ROOT = migration.ROOT
SOURCE = migration.SOURCE
TARGET = migration.TARGET
LOG = ROOT / "1.txt"


def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def fail(message: str) -> None:
    log("[ERROR] " + message)
    raise RuntimeError(message)


def file_map(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file()
    }


def replace_if_present(relative: str, old: str, new: str) -> None:
    path = TARGET / relative
    if not path.is_file():
        fail(f"Expected file missing: {relative}")

    content = path.read_text(encoding="utf-8")

    if old not in content:
        if new in content:
            log(f"Already migrated: {relative}")
        else:
            log(f"No matching reference, unchanged: {relative}")
        return

    path.write_text(content.replace(old, new), encoding="utf-8")
    log(f"Replaced reference: {relative}")


def main() -> None:
    log("")
    log("Repair: fumadocs-ui -> docs-ui")
    log("Started: " + datetime.now().astimezone().isoformat())
    log("Repository: " + str(ROOT))

    if not SOURCE.is_dir():
        fail(f"Upstream package missing: {SOURCE}")
    if not TARGET.is_dir():
        fail(f"Partial target package missing: {TARGET}")

    source_files = file_map(SOURCE)
    target_files = file_map(TARGET)

    if set(source_files) != set(target_files):
        fail("Source and target file trees differ; refusing to continue")

    log("[1/4] Resuming exact source reference replacements")

    for relative in migration.CORE_FILES:
        replace_if_present(relative, "fumadocs-core/", "docs-core/")

    for relative in migration.UI_DIAGNOSTIC_FILES:
        replace_if_present(relative, "fumadocs-ui/", "docs-ui/")

    log("[2/4] Verifying package metadata")

    manifest_path = TARGET / "package.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("name") != "docs-ui":
        fail("Package identity is not docs-ui")

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps = manifest.get(section, {})
        for name in (
            "@fumadocs/tailwind",
            "@fumadocs/cli",
            "fumadocs-core",
            "tsconfig",
        ):
            if name in deps:
                fail(f"Old workspace dependency remains: {section}.{name}")

    tsconfig = json.loads(
        (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    )
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        fail("TypeScript inheritance is incorrect")

    registry = (TARGET / "registry/index.ts").read_text(encoding="utf-8")
    if "'docs-core': null" not in registry or "'docs-ui': null" not in registry:
        fail("Registry workspace references are incorrect")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("Registry dependencies: PASS")

    log("[3/4] Verifying file integrity")

    allowed = (
        set(migration.CORE_FILES)
        | set(migration.UI_DIAGNOSTIC_FILES)
        | {"package.json", "tsconfig.json", "registry/index.ts"}
    )
    target_files = file_map(TARGET)

    for relative, digest in source_files.items():
        if relative not in allowed and target_files[relative] != digest:
            fail(f"Unexpected modification: {relative}")

    for relative in migration.CORE_FILES:
        content = (TARGET / relative).read_text(encoding="utf-8")
        if "fumadocs-core/" in content:
            fail(f"Old core import remains: {relative}")

    for relative in migration.UI_DIAGNOSTIC_FILES:
        content = (TARGET / relative).read_text(encoding="utf-8")
        if "fumadocs-ui/" in content:
            fail(f"Old UI diagnostic path remains: {relative}")

    log("Complete file tree integrity: PASS")
    log("Unmodified file integrity: PASS")
    log("Allowlisted reference verification: PASS")

    log("[4/4] Updating root pnpm lockfile")
    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    for line in result.stdout.splitlines():
        log(line)

    if result.returncode != 0:
        fail("pnpm install --lockfile-only failed")

    log("Repair result: SUCCESS")
    log("Target: packages/docs-ui")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("Repair result: FAILED")
        log(str(exc))
        sys.exit(1)
