
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/base-ui"
TARGET = ROOT / "packages/docs-base-ui"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/base-ui"
NEW_NAME = "docs-base-ui"

EXPECTED_FILES = {
    "CHANGELOG.md",
    "README.md",
    "build.ts",
    "package.json",
}

CHANGED_FILES = {
    "package.json",
    "build.ts",
}

BUILD_REPLACEMENTS = {
    "'@fumadocs/ui'": ("'docs-ui'", 1),
    "'../ui'": ("'../docs-ui'", 1),
}


def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def fail(message: str) -> None:
    raise RuntimeError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path: Path) -> set[str]:
    return {
        p.relative_to(path).as_posix()
        for p in path.rglob("*")
        if p.is_file()
    }


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def expected_manifest(source_data: dict) -> dict:
    data = json.loads(json.dumps(source_data))

    if data.get("name") != OLD_NAME:
        fail(
            f"Unexpected package name: "
            f"{data.get('name')!r}, expected {OLD_NAME!r}"
        )

    dependencies = data.get("dependencies", {})
    if dependencies != {
        "@fumadocs/ui": "workspace:fumadocs-ui@*"
    }:
        fail(f"Unexpected dependencies: {dependencies!r}")

    data["name"] = NEW_NAME
    data["dependencies"] = {
        "docs-ui": "workspace:*"
    }

    return data


def expected_build(source_text: str) -> str:
    result = source_text

    for old, (new, expected_count) in BUILD_REPLACEMENTS.items():
        actual = result.count(old)

        if actual != expected_count:
            fail(
                f"Unexpected build.ts reference count: "
                f"{old!r}, expected={expected_count}, actual={actual}"
            )

        result = result.replace(old, new)

    return result


def prepare_source() -> None:
    if not SOURCE.is_dir():
        fail(f"Upstream package not found: {SOURCE}")

    actual_files = inventory(SOURCE)

    if actual_files != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - actual_files)
        unexpected = sorted(actual_files - EXPECTED_FILES)

        fail(
            "Upstream file inventory mismatch\n"
            f"Missing: {missing}\n"
            f"Unexpected: {unexpected}"
        )

    log(f"Upstream file inventory: PASS ({len(actual_files)} files)")

    source_manifest = read_json(SOURCE / "package.json")
    expected_manifest(source_manifest)
    log("Package metadata precheck: PASS")

    source_build = (SOURCE / "build.ts").read_text(encoding="utf-8")
    expected_build(source_build)
    log("Build reference precheck: PASS")


def prepare_target() -> None:
    if TARGET.exists():
        if not TARGET.is_dir():
            fail(f"Target exists but is not a directory: {TARGET}")

        actual_files = inventory(TARGET)

        if actual_files != EXPECTED_FILES:
            missing = sorted(EXPECTED_FILES - actual_files)
            unexpected = sorted(actual_files - EXPECTED_FILES)

            fail(
                "Existing target inventory mismatch; refusing to overwrite\n"
                f"Missing: {missing}\n"
                f"Unexpected: {unexpected}"
            )

        log("Existing target inventory: PASS")
        return

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE, TARGET)
    log(f"Copied complete package to {TARGET}")


def apply_json() -> None:
    source_path = SOURCE / "package.json"
    target_path = TARGET / "package.json"

    source_data = read_json(source_path)
    expected_data = expected_manifest(source_data)

    current_data = read_json(target_path)

    if current_data == expected_data:
        log("Already migrated: package.json")
        return

    if current_data != source_data:
        fail("package.json differs from both upstream and expected result")

    write_json(target_path, expected_data)
    log("Migrated: package.json")


def apply_build() -> None:
    source_path = SOURCE / "build.ts"
    target_path = TARGET / "build.ts"

    source_text = source_path.read_text(encoding="utf-8")
    expected_text = expected_build(source_text)
    current_text = target_path.read_text(encoding="utf-8")

    if current_text == expected_text:
        log("Already migrated: build.ts")
        return

    if current_text != source_text:
        fail("build.ts differs from both upstream and expected result")

    target_path.write_text(expected_text, encoding="utf-8")
    log("Migrated: build.ts")


def verify() -> None:
    if inventory(TARGET) != EXPECTED_FILES:
        fail("File inventory verification failed")

    log("File inventory: PASS")

    expected_data = expected_manifest(read_json(SOURCE / "package.json"))
    actual_data = read_json(TARGET / "package.json")

    if actual_data != expected_data:
        fail("Package metadata verification failed")

    log("Package identity and workspace dependency: PASS")

    source_build = (SOURCE / "build.ts").read_text(encoding="utf-8")
    expected_text = expected_build(source_build)
    actual_text = (TARGET / "build.ts").read_text(encoding="utf-8")

    if actual_text != expected_text:
        fail("build.ts migration verification failed")

    for old in BUILD_REPLACEMENTS:
        if old in actual_text:
            fail(f"Old build reference remains: {old}")

    log("Build package references: PASS")

    for name in EXPECTED_FILES - CHANGED_FILES:
        if digest(SOURCE / name) != digest(TARGET / name):
            fail(f"Unmodified upstream file changed: {name}")

    log("README and CHANGELOG preserved: PASS")
    log("Unmodified upstream files: PASS")


def run(command: list[str]) -> None:
    log("$ " + " ".join(command))

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    output = result.stdout or ""
    if output:
        for line in output.rstrip().splitlines():
            log(line)

    if result.returncode != 0:
        fail(
            f"Command failed with exit code {result.returncode}: "
            f"{' '.join(command)}"
        )


def verify_lockfile() -> None:
    lockfile = ROOT / "pnpm-lock.yaml"

    if not lockfile.is_file():
        fail("pnpm-lock.yaml not found")

    content = lockfile.read_text(encoding="utf-8")
    importer = "  packages/docs-base-ui:"

    if importer not in content:
        fail(f"Lockfile importer not found: {importer.strip()}")

    log("Lockfile importer: PASS")


def main() -> None:
    log("=" * 72)
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    log("[1/4] Checking upstream package")
    prepare_source()

    log("[2/4] Copying and migrating package")
    prepare_target()
    apply_json()
    apply_build()

    log("[3/4] Verifying migration")
    verify()

    log("[4/4] Updating root pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])
    verify_lockfile()

    log("=" * 72)
    log(f"SUCCESS: {OLD_NAME} -> {NEW_NAME}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 72)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
