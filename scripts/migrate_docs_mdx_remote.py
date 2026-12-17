#!/usr/bin/env python3

from copy import deepcopy
from datetime import datetime
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/mdx-remote"
TARGET = ROOT / "packages/docs-mdx-remote"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/mdx-remote"
NEW_NAME = "docs-mdx-remote"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "package.json",
    "src/client/index.ts",
    "src/compile.ts",
    "src/index.ts",
    "src/render.ts",
    "src/utils.ts",
    "test/fixtures/file.mdx",
    "test/fixtures/file.mdx.full.js",
    "test/fixtures/file.mdx.js",
    "test/fixtures/file.mdx.json",
    "test/fixtures/file.mdx.production.js",
    "test/fixtures/index.mdx",
    "test/fixtures/index.mdx.full.js",
    "test/fixtures/index.mdx.js",
    "test/fixtures/index.mdx.json",
    "test/fixtures/index.mdx.production.js",
    "test/index.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

TEXT_TRANSFORMS = {
    "src/compile.ts": {
        "fumadocs-core/mdx-plugins": (
            "docs-core/mdx-plugins",
            1,
        ),
        "fumadocs-core/toc": (
            "docs-core/toc",
            1,
        ),
    },
    "src/index.ts": {
        "fumadocs-core/toc": (
            "docs-core/toc",
            1,
        ),
    },
    "src/utils.ts": {
        "fumadocs-core/content/md/frontmatter": (
            "docs-core/content/md/frontmatter",
            1,
        ),
    },
}


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_inventory(directory):
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def move_dependency(dependencies, old, new, section):
    if old not in dependencies:
        raise RuntimeError(f"Missing dependency: {section}/{old}")

    if new in dependencies:
        raise RuntimeError(
            f"Both old and new dependencies exist: {section}/{old}"
        )

    dependencies[new] = dependencies.pop(old)


def expected_manifest():
    source = read_json(SOURCE / "package.json")
    expected = deepcopy(source)

    if source.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected upstream package name: {source.get('name')}"
        )

    expected["name"] = NEW_NAME

    move_dependency(
        expected["devDependencies"],
        "fumadocs-core",
        "docs-core",
        "devDependencies",
    )
    move_dependency(
        expected["devDependencies"],
        "tsconfig",
        "docs-tsconfig",
        "devDependencies",
    )
    move_dependency(
        expected["peerDependencies"],
        "fumadocs-core",
        "docs-core",
        "peerDependencies",
    )

    return source, expected


def expected_tsconfig():
    source = read_json(SOURCE / "tsconfig.json")
    expected = deepcopy(source)

    if source.get("extends") != "tsconfig/base.json":
        raise RuntimeError(
            f"Unexpected TypeScript inheritance: {source.get('extends')}"
        )

    expected["extends"] = "docs-tsconfig/base.json"
    return source, expected


def expected_text(relative):
    content = (SOURCE / relative).read_text(encoding="utf-8")

    for old, (new, count) in TEXT_TRANSFORMS[relative].items():
        actual = content.count(old)
        if actual != count:
            raise RuntimeError(
                f"{relative}: expected {count} occurrences of "
                f"{old!r}, found {actual}"
            )
        content = content.replace(old, new)

    return content


def apply_json_file(relative, source_data, expected_data):
    path = TARGET / relative
    current = read_json(path)

    if current == expected_data:
        return

    if current != source_data:
        raise RuntimeError(
            f"Unexpected existing changes; refusing to overwrite: {relative}"
        )

    write_json(path, expected_data)


def apply_text_file(relative):
    source_content = (SOURCE / relative).read_text(encoding="utf-8")
    expected_content = expected_text(relative)
    target_path = TARGET / relative

    current = target_path.read_text(encoding="utf-8")

    if current == expected_content:
        return

    if current != source_content:
        raise RuntimeError(
            f"Unexpected existing changes; refusing to overwrite: {relative}"
        )

    target_path.write_text(expected_content, encoding="utf-8")


def run(command):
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

    if result.returncode:
        raise RuntimeError(f"Command failed with exit code {result.returncode}")


def prepare_target():
    if not SOURCE.is_dir():
        raise RuntimeError(f"Upstream package not found: {SOURCE}")

    source_files = file_inventory(SOURCE)

    if source_files != EXPECTED_FILES:
        raise RuntimeError(
            "Unexpected upstream file inventory: "
            f"missing={sorted(EXPECTED_FILES - source_files)}, "
            f"extra={sorted(source_files - EXPECTED_FILES)}"
        )

    expected_manifest()

    if TARGET.exists():
        target_files = file_inventory(TARGET)

        if target_files != EXPECTED_FILES:
            raise RuntimeError(
                "Existing target inventory mismatch; refusing to overwrite: "
                f"missing={sorted(EXPECTED_FILES - target_files)}, "
                f"extra={sorted(target_files - EXPECTED_FILES)}"
            )
    else:
        shutil.copytree(SOURCE, TARGET)

    log(f"Upstream files: {len(source_files)}")
    log("File inventory: PASS")


def migrate():
    log("[1/4] Checking upstream package")
    prepare_target()

    log("[2/4] Migrating package identity and internal references")

    source_manifest, manifest = expected_manifest()
    apply_json_file("package.json", source_manifest, manifest)

    source_tsconfig, tsconfig = expected_tsconfig()
    apply_json_file("tsconfig.json", source_tsconfig, tsconfig)

    for relative in TEXT_TRANSFORMS:
        apply_text_file(relative)

    log("[3/4] Verifying migration")
    verify()


def verify():
    source_files = file_inventory(SOURCE)
    target_files = file_inventory(TARGET)

    if source_files != target_files:
        raise RuntimeError("Package file inventory mismatch")

    source_manifest, expected = expected_manifest()
    actual = read_json(TARGET / "package.json")

    if actual != expected:
        raise RuntimeError("Package metadata mismatch")

    source_tsconfig, expected_tsconfig_data = expected_tsconfig()
    actual_tsconfig = read_json(TARGET / "tsconfig.json")

    if actual_tsconfig != expected_tsconfig_data:
        raise RuntimeError("TypeScript configuration mismatch")

    for relative in TEXT_TRANSFORMS:
        actual_text = (TARGET / relative).read_text(encoding="utf-8")
        if actual_text != expected_text(relative):
            raise RuntimeError(f"Source reference mismatch: {relative}")

    for relative in sorted(EXPECTED_FILES - {
        "package.json",
        "tsconfig.json",
        *TEXT_TRANSFORMS.keys(),
    }):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(f"Upstream file changed unexpectedly: {relative}")

    if actual["name"] != NEW_NAME:
        raise RuntimeError("Package name mismatch")

    if actual["devDependencies"].get("docs-core") != "workspace:*":
        raise RuntimeError("docs-core workspace dependency mismatch")

    if actual["devDependencies"].get("docs-tsconfig") != "workspace:*":
        raise RuntimeError("docs-tsconfig workspace dependency mismatch")

    if actual["peerDependencies"].get("docs-core") != (
        source_manifest["peerDependencies"]["fumadocs-core"]
    ):
        raise RuntimeError("docs-core peer dependency range mismatch")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Core source references: PASS")
    log("Test fixtures preserved: PASS")
    log("Build and test configuration preserved: PASS")
    log("CHANGELOG preserved: PASS")
    log("Unmodified upstream files: PASS")


def verify_lockfile():
    lockfile = ROOT / "pnpm-lock.yaml"
    content = lockfile.read_text(encoding="utf-8")

    if "  packages/docs-mdx-remote:" not in content:
        raise RuntimeError("Lockfile importer not found: docs-mdx-remote")

    log("Lockfile importer: PASS")


def main():
    log()
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    migrate()

    log("[4/4] Updating root pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])

    verify_lockfile()

    log("Migration result: SUCCESS")
    log(f"Source: {SOURCE.relative_to(ROOT)}")
    log(f"Target: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)