
#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/shared"
TARGET = ROOT / "packages/docs-shared"
LOG = ROOT / "1.txt"

OLD_NAME = "shared"
NEW_NAME = "docs-shared"

EXPECTED_FILES = {
    ".gitignore",
    "code-output.ts",
    "code-tab.ts",
    "compile-package-translations.ts",
    "frontmatter-code.ts",
    "heading-id.ts",
    "local-md.ts",
    "package.json",
    "registry.ts",
    "show.ts",
    "steps.ts",
    "structured-data.ts",
    "structured-records.ts",
    "toc.ts",
    "tsconfig.json",
    "vendor-plugin.ts",
}

# Each count is checked against the upstream source before any modification.
TEXT_REPLACEMENTS = {
    "structured-records.ts": {
        "fumadocs-core": 2,
    },
    "heading-id.ts": {
        "fumadocs-core": 1,
    },
    "local-md.ts": {
        "fumadocs-core": 4,
        "@fumadocs/local-content": 1,
    },
    "structured-data.ts": {
        "fumadocs-core": 2,
    },
    "code-output.ts": {
        "fumadocs-core": 5,
    },
    "frontmatter-code.ts": {
        "fumadocs-core": 1,
    },
}

PACKAGE_REPLACEMENTS = {
    "@fumadocs/cli": "docs-cli",
    "@fumadocs/local-content": "docs-local-content",
    "fumadocs-core": "docs-core",
    "tsconfig": "docs-tsconfig",
}

CHANGED_FILES = {
    "package.json",
    "tsconfig.json",
    *TEXT_REPLACEMENTS.keys(),
}


def log(message: str) -> None:
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def fail(message: str) -> None:
    raise RuntimeError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(directory: Path) -> set[str]:
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def expected_manifest() -> dict:
    manifest = read_json(SOURCE / "package.json")

    if manifest.get("name") != OLD_NAME:
        fail(
            f"Unexpected upstream package name: "
            f"{manifest.get('name')!r}, expected {OLD_NAME!r}"
        )

    manifest["name"] = NEW_NAME

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        dependencies = manifest.get(section, {})
        for old, new in PACKAGE_REPLACEMENTS.items():
            if old in dependencies:
                dependencies[new] = dependencies.pop(old)

    return manifest


def expected_tsconfig() -> dict:
    config = read_json(SOURCE / "tsconfig.json")

    if config.get("extends") != "tsconfig/base.json":
        fail(
            "Unexpected tsconfig extends: "
            f"{config.get('extends')!r}"
        )

    config["extends"] = "docs-tsconfig/base.json"
    return config


def expected_text(relative: str, original: str) -> str:
    for old, expected_count in TEXT_REPLACEMENTS[relative].items():
        actual_count = original.count(old)
        if actual_count != expected_count:
            fail(
                f"Unexpected reference count in {relative}: "
                f"{old!r}, expected={expected_count}, actual={actual_count}"
            )

    result = original
    for old in TEXT_REPLACEMENTS[relative]:
        new = {
            "fumadocs-core": "docs-core",
            "@fumadocs/local-content": "docs-local-content",
        }[old]
        result = result.replace(old, new)

    return result


def check_upstream() -> dict[str, str]:
    if not SOURCE.is_dir():
        fail(f"Upstream package not found: {SOURCE}")

    actual = inventory(SOURCE)
    if actual != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - actual)
        extra = sorted(actual - EXPECTED_FILES)
        fail(f"Upstream file inventory mismatch. Missing={missing}, extra={extra}")

    log(f"Upstream files: {len(actual)}")
    log("Upstream file inventory: PASS")

    # Validate all metadata and source reference assumptions before copying.
    expected_manifest()
    expected_tsconfig()

    for relative in TEXT_REPLACEMENTS:
        source_text = (SOURCE / relative).read_text(encoding="utf-8")
        expected_text(relative, source_text)

    log("Package metadata precheck: PASS")
    log("Source reference counts: PASS")

    return {
        relative: digest(SOURCE / relative)
        for relative in EXPECTED_FILES
    }


def prepare_target() -> None:
    if TARGET.exists():
        actual = inventory(TARGET)
        if actual != EXPECTED_FILES:
            missing = sorted(EXPECTED_FILES - actual)
            extra = sorted(actual - EXPECTED_FILES)
            fail(
                "Target already exists with unexpected inventory; "
                f"refusing to overwrite. Missing={missing}, extra={extra}"
            )
        log(f"Target already exists: {TARGET}")
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE, TARGET)
        log(f"Copied complete package to {TARGET}")


def apply_json(relative: str, expected: dict) -> None:
    source_bytes = (SOURCE / relative).read_bytes()
    target_path = TARGET / relative
    target_bytes = target_path.read_bytes()

    expected_bytes = (
        json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")

    if target_bytes == expected_bytes:
        log(f"Already migrated: {relative}")
        return

    if target_bytes != source_bytes:
        fail(f"Refusing to overwrite modified target file: {relative}")

    target_path.write_bytes(expected_bytes)
    log(f"Migrated: {relative}")


def apply_text(relative: str) -> None:
    source_path = SOURCE / relative
    target_path = TARGET / relative

    original = source_path.read_text(encoding="utf-8")
    expected = expected_text(relative, original)
    current = target_path.read_text(encoding="utf-8")

    if current == expected:
        log(f"Already migrated: {relative}")
        return

    if current != original:
        fail(f"Refusing to overwrite modified target file: {relative}")

    target_path.write_text(expected, encoding="utf-8")
    log(f"Migrated: {relative}")


def verify(source_hashes: dict[str, str]) -> None:
    if inventory(TARGET) != EXPECTED_FILES:
        fail("Target file inventory verification failed")
    log("File inventory: PASS")

    if read_json(TARGET / "package.json") != expected_manifest():
        fail("Package metadata verification failed")
    log("Package identity and workspace dependencies: PASS")

    if read_json(TARGET / "tsconfig.json") != expected_tsconfig():
        fail("TypeScript configuration verification failed")
    log("TypeScript configuration: PASS")

    for relative in TEXT_REPLACEMENTS:
        actual = (TARGET / relative).read_text(encoding="utf-8")
        expected = expected_text(
            relative,
            (SOURCE / relative).read_text(encoding="utf-8"),
        )
        if actual != expected:
            fail(f"Source reference verification failed: {relative}")

    log("Core source references: PASS")
    log("Local content source references: PASS")

    # Every file outside the explicitly allowed migration set must remain
    # byte-for-byte identical to the upstream package.
    for relative in EXPECTED_FILES - CHANGED_FILES:
        if digest(TARGET / relative) != source_hashes[relative]:
            fail(f"Unmodified upstream file changed: {relative}")

    log("Unmodified upstream files: PASS")

    for relative in ("CHANGELOG.md", "README.md"):
        if relative in EXPECTED_FILES:
            if digest(TARGET / relative) != source_hashes[relative]:
                fail(f"{relative} was modified")
            log(f"{relative} preserved: PASS")


def run_command(args: list[str]) -> None:
    log("$ " + " ".join(args))
    process = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if process.stdout:
        for line in process.stdout.splitlines():
            log(line)

    if process.returncode != 0:
        fail(f"Command failed with exit code {process.returncode}: {args}")


def verify_lockfile() -> None:
    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.is_file():
        fail("pnpm-lock.yaml not found")

    content = lockfile.read_text(encoding="utf-8")
    importer = "  packages/docs-shared:"

    if importer not in content:
        fail(f"Lockfile importer not found: {importer.strip()}")

    log("Lockfile importer: PASS")


def main() -> None:
    log("=" * 72)
    log("Migration: shared -> docs-shared")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    log("[1/4] Checking upstream package")
    source_hashes = check_upstream()

    log("[2/4] Copying and migrating package")
    prepare_target()

    apply_json("package.json", expected_manifest())
    apply_json("tsconfig.json", expected_tsconfig())

    for relative in TEXT_REPLACEMENTS:
        apply_text(relative)

    log("[3/4] Verifying migration")
    verify(source_hashes)

    log("[4/4] Updating root pnpm lockfile")
    run_command(["pnpm", "install", "--lockfile-only"])
    verify_lockfile()

    log("=" * 72)
    log("SUCCESS: shared -> docs-shared")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 72)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        log(f"Migration result: FAILED")
        log(f"ERROR: {error}")
        sys.exit(1)
