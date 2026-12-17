
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/twoslash"
TARGET = ROOT / "packages/docs-twoslash"
LOG = ROOT / "1.txt"

OLD_NAME = "fumadocs-twoslash"
NEW_NAME = "docs-twoslash"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "README.md",
    "package.json",
    "src/cache-fs.ts",
    "src/icons.ts",
    "src/index.ts",
    "src/notations.ts",
    "src/renderer.ts",
    "src/transformer.ts",
    "src/twoslasher.ts",
    "src/ui/cn.ts",
    "src/ui/index.ts",
    "src/ui/popup.tsx",
    "styles/twoslash.css",
    "test/transformer.test.ts",
    "test/twoslasher.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

TEXT_REPLACEMENTS = {
    "src/renderer.ts": {
        OLD_NAME: (NEW_NAME, 2),
    },
    "src/transformer.ts": {
        OLD_NAME: (NEW_NAME, 1),
    },
    "test/transformer.test.ts": {
        "fumadocs-core": ("docs-core", 1),
    },
}

CHANGED_FILES = {
    "package.json",
    "tsconfig.json",
    *TEXT_REPLACEMENTS.keys(),
}


def log(message: str) -> None:
    print(message)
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
        fail(f"Unexpected upstream package name: {manifest.get('name')}")

    manifest["name"] = NEW_NAME

    dependency_maps = {
        "dependencies": {},
        "devDependencies": {
            "fumadocs-core": "docs-core",
            "fumadocs-ui": "docs-ui",
            "tsconfig": "docs-tsconfig",
        },
        "peerDependencies": {
            "fumadocs-core": "docs-core",
            "fumadocs-ui": "docs-ui",
        },
    }

    for section, mapping in dependency_maps.items():
        deps = manifest.get(section, {})
        for old, new in mapping.items():
            if old not in deps:
                fail(f"Missing expected dependency: {section}.{old}")
            deps[new] = deps.pop(old)

    return manifest


def expected_tsconfig() -> dict:
    config = read_json(SOURCE / "tsconfig.json")

    if config.get("extends") != "tsconfig/react-library.json":
        fail(f"Unexpected tsconfig extends: {config.get('extends')}")

    config["extends"] = "docs-tsconfig/react-library.json"
    return config


def expected_text(relative: str) -> str:
    source_text = (SOURCE / relative).read_text(encoding="utf-8")
    result = source_text

    for old, (new, expected_count) in TEXT_REPLACEMENTS[relative].items():
        actual = result.count(old)
        if actual != expected_count:
            fail(
                f"Unexpected reference count in {relative}: "
                f"{old!r}, expected={expected_count}, actual={actual}"
            )
        result = result.replace(old, new)

    return result


def prepare_target() -> None:
    if not SOURCE.is_dir():
        fail(f"Upstream package does not exist: {SOURCE}")

    source_files = inventory(SOURCE)
    log(f"Upstream files: {len(source_files)}")

    if source_files != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - source_files)
        unexpected = sorted(source_files - EXPECTED_FILES)
        fail(
            "Upstream file inventory mismatch\n"
            f"Missing: {missing}\nUnexpected: {unexpected}"
        )

    log("Upstream file inventory: PASS")

    # Validate all expected transformations before touching the target.
    expected_manifest()
    expected_tsconfig()

    for relative in TEXT_REPLACEMENTS:
        expected_text(relative)

    if TARGET.exists():
        target_files = inventory(TARGET)
        if target_files != EXPECTED_FILES:
            fail(
                "Target directory exists with unexpected file inventory; "
                "refusing to overwrite."
            )
        log(f"Existing target inventory: PASS ({len(target_files)} files)")
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE, TARGET)
        log(f"Copied complete package to {TARGET}")


def apply_json(relative: str, expected: dict) -> None:
    source_value = read_json(SOURCE / relative)
    target_path = TARGET / relative
    current = read_json(target_path)

    if current == expected:
        log(f"Already migrated: {relative}")
        return

    if current != source_value:
        fail(f"Target has unexpected modifications: {relative}")

    write_json(target_path, expected)
    log(f"Migrated: {relative}")


def apply_text(relative: str) -> None:
    source_text = (SOURCE / relative).read_text(encoding="utf-8")
    target_path = TARGET / relative
    current = target_path.read_text(encoding="utf-8")
    expected = expected_text(relative)

    if current == expected:
        log(f"Already migrated: {relative}")
        return

    if current != source_text:
        fail(f"Target has unexpected modifications: {relative}")

    target_path.write_text(expected, encoding="utf-8")
    log(f"Migrated: {relative}")


def verify() -> None:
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
        if actual != expected_text(relative):
            fail(f"Source reference verification failed: {relative}")

    log("Runtime self-references: PASS")
    log("Core test references: PASS")

    # All other files must remain byte-for-byte identical to upstream.
    for relative in EXPECTED_FILES - CHANGED_FILES:
        if digest(SOURCE / relative) != digest(TARGET / relative):
            fail(f"Unmodified upstream file changed: {relative}")

    log("CHANGELOG and README preserved: PASS")
    log("Styles, tests and build configuration preserved: PASS")
    log("Unmodified upstream files: PASS")


def run(command: list[str]) -> None:
    log("$ " + " ".join(command))

    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    assert process.stdout is not None
    for line in process.stdout:
        log(line.rstrip())

    code = process.wait()
    if code != 0:
        fail(f"Command failed with exit code {code}: {' '.join(command)}")


def verify_lockfile() -> None:
    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.exists():
        fail("pnpm-lock.yaml does not exist")

    content = lockfile.read_text(encoding="utf-8")
    importer = "packages/docs-twoslash:"

    if importer not in content:
        fail(f"Lockfile importer missing: {importer}")

    log("Lockfile importer: PASS")


def main() -> None:
    log("=" * 72)
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    log("[1/4] Preparing expected package contents")
    prepare_target()

    log("[2/4] Applying package identity and reference migration")
    apply_json("package.json", expected_manifest())
    apply_json("tsconfig.json", expected_tsconfig())

    for relative in TEXT_REPLACEMENTS:
        apply_text(relative)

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
        log(f"Migration result: FAILED")
        log(str(exc))
        sys.exit(1)
