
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
SOURCE = ROOT / "fumadocs-dev/packages/content-collections"
TARGET = ROOT / "packages/docs-content-collections"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/content-collections"
NEW_NAME = "docs-content-collections"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "README.md",
    "package.json",
    "src/configuration.ts",
    "src/index.ts",
    "src/resolve-plugins.ts",
    "src/types.ts",
    "tsconfig.json",
    "tsdown.config.ts",
}

ALLOWED_CHANGES = {
    "package.json",
    "tsconfig.json",
    "src/configuration.ts",
    "src/index.ts",
    "src/types.ts",
}

CORE_IMPORT_COUNTS = {
    "src/configuration.ts": 3,
    "src/index.ts": 1,
    "src/types.ts": 1,
}


class MigrationError(Exception):
    pass


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory(directory: Path) -> dict[str, bytes]:
    result = {}
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise MigrationError(f"Symlink not allowed: {path}")
        if path.is_file():
            relative = path.relative_to(directory).as_posix()
            result[relative] = path.read_bytes()
    return result


def read_json(data: bytes, label: str):
    try:
        return json.loads(data.decode("utf-8"))
    except Exception as exc:
        raise MigrationError(f"Invalid JSON: {label}: {exc}") from exc


def json_bytes(data) -> bytes:
    return (
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")


def transform_manifest(source: bytes) -> bytes:
    data = read_json(source, "package.json")

    if data.get("name") != OLD_NAME:
        if data.get("name") != NEW_NAME:
            raise MigrationError(
                f"Unexpected package name: {data.get('name')}"
            )

    data["name"] = NEW_NAME

    replacements = {
        "devDependencies": {
            "fumadocs-core": "docs-core",
            "tsconfig": "docs-tsconfig",
        },
        "peerDependencies": {
            "fumadocs-core": "docs-core",
        },
    }

    for section, mapping in replacements.items():
        deps = data.get(section, {})

        for old, new in mapping.items():
            if old in deps and new in deps:
                raise MigrationError(
                    f"Both old and new dependencies exist: {section}/{old}"
                )

            if old in deps:
                deps[new] = deps.pop(old)

    return json_bytes(data)


def transform_tsconfig(source: bytes) -> bytes:
    data = read_json(source, "tsconfig.json")

    old = "tsconfig/base.json"
    new = "docs-tsconfig/base.json"

    if data.get("extends") == old:
        data["extends"] = new
    elif data.get("extends") != new:
        raise MigrationError(
            f"Unexpected tsconfig extends: {data.get('extends')}"
        )

    return json_bytes(data)


def transform_core_import(relative: str, source: bytes) -> bytes:
    content = source.decode("utf-8")
    count = content.count("fumadocs-core")

    expected = CORE_IMPORT_COUNTS[relative]

    if count != expected and count != 0:
        raise MigrationError(
            f"{relative}: expected {expected} Core references, found {count}"
        )

    if count:
        content = content.replace("fumadocs-core", "docs-core")

    return content.encode("utf-8")


def expected_content(relative: str, source: bytes) -> bytes:
    if relative == "package.json":
        return transform_manifest(source)

    if relative == "tsconfig.json":
        return transform_tsconfig(source)

    if relative in CORE_IMPORT_COUNTS:
        return transform_core_import(relative, source)

    return source


def prepare_target(source_files: dict[str, bytes]):
    TARGET.mkdir(parents=True, exist_ok=True)

    current_files = inventory(TARGET)
    extra = set(current_files) - set(source_files)

    if extra:
        raise MigrationError(
            f"Target contains unexpected files: {sorted(extra)}"
        )

    for relative, original in source_files.items():
        path = TARGET / relative
        expected = expected_content(relative, original)

        if relative not in current_files:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
            continue

        current = current_files[relative]

        if current == expected:
            continue

        if current == original:
            path.write_bytes(expected)
            continue

        raise MigrationError(
            f"Refusing to overwrite modified target file: {relative}"
        )


def verify(source_files: dict[str, bytes]):
    target_files = inventory(TARGET)

    if set(target_files) != set(source_files):
        raise MigrationError(
            "File inventory mismatch: "
            f"missing={sorted(set(source_files) - set(target_files))}, "
            f"extra={sorted(set(target_files) - set(source_files))}"
        )

    for relative, original in source_files.items():
        expected = expected_content(relative, original)

        if target_files[relative] != expected:
            raise MigrationError(
                f"Unexpected target content: {relative}"
            )

        if relative not in ALLOWED_CHANGES:
            if target_files[relative] != original:
                raise MigrationError(
                    f"Unapproved file modification: {relative}"
                )

    manifest = read_json(target_files["package.json"], "target package.json")

    if manifest.get("name") != NEW_NAME:
        raise MigrationError("Package name verification failed")

    for section, name in (
        ("devDependencies", "docs-core"),
        ("devDependencies", "docs-tsconfig"),
        ("peerDependencies", "docs-core"),
    ):
        if name not in manifest.get(section, {}):
            raise MigrationError(
                f"Missing dependency: {section}/{name}"
            )

    if OLD_NAME in str(manifest):
        raise MigrationError("Old package identity remains in manifest")

    tsconfig = read_json(target_files["tsconfig.json"], "target tsconfig.json")

    if tsconfig.get("extends") != "docs-tsconfig/base.json":
        raise MigrationError("TypeScript inheritance verification failed")

    for relative, count in CORE_IMPORT_COUNTS.items():
        content = target_files[relative].decode("utf-8")

        if content.count("docs-core") != count:
            raise MigrationError(
                f"Core reference verification failed: {relative}"
            )

        if "fumadocs-core" in content:
            raise MigrationError(
                f"Old Core reference remains: {relative}"
            )

    if OLD_NAME.encode() in target_files["CHANGELOG.md"]:
        pass  # Historical changelog entries are intentionally preserved.

    log("File inventory: PASS")
    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Core source references: PASS")
    log("CHANGELOG preserved: PASS")
    log("Unmodified upstream files: PASS")


def update_lockfile():
    workspace = ROOT / "pnpm-workspace.yaml"

    if not workspace.is_file():
        raise MigrationError("Root pnpm-workspace.yaml not found")

    workspace_text = workspace.read_text(encoding="utf-8")

    if "packages/*" not in workspace_text:
        raise MigrationError(
            "Root workspace does not include packages/*"
        )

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
        raise MigrationError("pnpm install --lockfile-only failed")

    lockfile = ROOT / "pnpm-lock.yaml"

    if not lockfile.is_file():
        raise MigrationError("Root pnpm-lock.yaml not found")

    lock_text = lockfile.read_text(encoding="utf-8")

    if "packages/docs-content-collections:" not in lock_text:
        raise MigrationError(
            "Lockfile importer for docs-content-collections is missing"
        )

    log("Lockfile importer: PASS")


def main():
    log()
    log(
        "Migration: @fumadocs/content-collections "
        "-> docs-content-collections"
    )
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    if not SOURCE.is_dir():
        raise MigrationError(f"Source package not found: {SOURCE}")

    source_files = inventory(SOURCE)

    if set(source_files) != EXPECTED_FILES:
        raise MigrationError(
            "Unexpected upstream file inventory: "
            f"missing={sorted(EXPECTED_FILES - set(source_files))}, "
            f"extra={sorted(set(source_files) - EXPECTED_FILES)}"
        )

    log("[1/4] Checking upstream package")
    log(f"Upstream files: {len(source_files)}")

    log("[2/4] Copying and migrating package")
    prepare_target(source_files)

    log("[3/4] Verifying migration")
    verify(source_files)

    # Confirm the upstream source has not changed.
    if inventory(SOURCE) != source_files:
        raise MigrationError("Upstream source was modified")

    update_lockfile()

    log("Migration result: SUCCESS")
    log(f"Source: {SOURCE.relative_to(ROOT)}")
    log(f"Target: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        log("Migration result: FAILED")
        sys.exit(1)
