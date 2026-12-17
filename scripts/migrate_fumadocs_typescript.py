
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/typescript"
TARGET = ROOT / "packages/docs-typescript"
LOG = ROOT / "1.txt"

OLD_NAME = "fumadocs-typescript"
NEW_NAME = "docs-typescript"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "README.md",
    "package.json",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
    "src/index.ts",
    "src/cache/fs-cache.ts",
    "src/cache/index.ts",
    "src/lib/base.ts",
    "src/lib/get-simple-form.ts",
    "src/lib/parse-tags.ts",
    "src/lib/project.ts",
    "src/lib/remark-auto-type-table.ts",
    "src/lib/type-table.ts",
    "src/markdown.ts",
    "src/ui/auto-type-table.tsx",
    "src/ui/index.ts",
    "test/index.test.ts",
    "test/parse-tags.test.ts",
    "test/type-gen.test.ts",
    "test/fixtures/test-2.ts",
    "test/fixtures/test.mdx",
    "test/fixtures/test.output.js",
    "test/fixtures/test.output.json",
    "test/fixtures/test.ts",
}

CORE_REFERENCES = {
    "src/lib/remark-auto-type-table.ts": 4,
    "src/markdown.ts": 4,
    "src/ui/auto-type-table.tsx": 2,
    "test/type-gen.test.ts": 4,
}

UI_REFERENCES = {
    "src/ui/auto-type-table.tsx": 2,
}

DEPENDENCY_MAP = {
    "fumadocs-core": "docs-core",
    "fumadocs-ui": "docs-ui",
    "tsconfig": "docs-tsconfig",
}


def log(message: str = "") -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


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
        raise RuntimeError(
            f"Unexpected upstream package name: {manifest.get('name')!r}"
        )

    manifest["name"] = NEW_NAME

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = manifest.get(section, {})
        for old, new in DEPENDENCY_MAP.items():
            if old in dependencies:
                dependencies[new] = dependencies.pop(old)

    return manifest


def expected_tsconfig() -> dict:
    config = read_json(SOURCE / "tsconfig.json")

    if config.get("extends") != "tsconfig/react-library.json":
        raise RuntimeError(
            f"Unexpected tsconfig extends: {config.get('extends')!r}"
        )

    config["extends"] = "docs-tsconfig/react-library.json"
    return config


def expected_source_text(relative: str, original: str) -> str:
    result = original

    core_count = CORE_REFERENCES.get(relative, 0)
    if core_count:
        actual = result.count("fumadocs-core")
        if actual != core_count:
            raise RuntimeError(
                f"Unexpected Core reference count in {relative}: "
                f"expected={core_count}, actual={actual}"
            )
        result = result.replace("fumadocs-core", "docs-core")

    ui_count = UI_REFERENCES.get(relative, 0)
    if ui_count:
        actual = result.count("fumadocs-ui")
        if actual != ui_count:
            raise RuntimeError(
                f"Unexpected UI reference count in {relative}: "
                f"expected={ui_count}, actual={actual}"
            )
        result = result.replace("fumadocs-ui", "docs-ui")

    return result


def prepare_target() -> None:
    if not SOURCE.is_dir():
        raise RuntimeError(f"Upstream package does not exist: {SOURCE}")

    source_files = inventory(SOURCE)
    log(f"Upstream files: {len(source_files)}")

    if source_files != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - source_files)
        unexpected = sorted(source_files - EXPECTED_FILES)
        raise RuntimeError(
            f"Upstream inventory mismatch\n"
            f"Missing: {missing}\nUnexpected: {unexpected}"
        )

    log("Upstream file inventory: PASS")

    expected_manifest()
    expected_tsconfig()

    if TARGET.exists():
        target_files = inventory(TARGET)
        if target_files != EXPECTED_FILES:
            missing = sorted(EXPECTED_FILES - target_files)
            unexpected = sorted(target_files - EXPECTED_FILES)
            raise RuntimeError(
                f"Target inventory mismatch; refusing to overwrite\n"
                f"Missing: {missing}\nUnexpected: {unexpected}"
            )
        log("Existing target inventory: PASS")
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE, TARGET)
        log(f"Copied complete package to {TARGET}")


def apply_json(relative: str, expected: dict) -> None:
    source_path = SOURCE / relative
    target_path = TARGET / relative

    original = read_json(source_path)
    current = read_json(target_path)

    if current == expected:
        log(f"Already migrated: {relative}")
        return

    if current != original:
        raise RuntimeError(
            f"Target JSON differs from both upstream and expected result: "
            f"{relative}"
        )

    write_json(target_path, expected)
    log(f"Migrated: {relative}")


def apply_text(relative: str) -> None:
    source_path = SOURCE / relative
    target_path = TARGET / relative

    original = source_path.read_text(encoding="utf-8")
    expected = expected_source_text(relative, original)
    current = target_path.read_text(encoding="utf-8")

    if current == expected:
        log(f"Already migrated: {relative}")
        return

    if current != original:
        raise RuntimeError(
            f"Target text differs from both upstream and expected result: "
            f"{relative}"
        )

    target_path.write_text(expected, encoding="utf-8")
    log(f"Migrated: {relative}")


def verify() -> None:
    source_files = inventory(SOURCE)
    target_files = inventory(TARGET)

    if source_files != target_files:
        raise RuntimeError("File inventory verification failed")

    log("File inventory: PASS")

    if read_json(TARGET / "package.json") != expected_manifest():
        raise RuntimeError("Package metadata verification failed")

    log("Package identity and workspace dependencies: PASS")

    if read_json(TARGET / "tsconfig.json") != expected_tsconfig():
        raise RuntimeError("TypeScript configuration verification failed")

    log("TypeScript configuration: PASS")

    for relative, count in CORE_REFERENCES.items():
        content = (TARGET / relative).read_text(encoding="utf-8")
        actual = content.count("docs-core")
        if actual != count:
            raise RuntimeError(
                f"Core reference verification failed in {relative}: "
                f"expected={count}, actual={actual}"
            )

    log("Core source and test references: PASS")

    for relative, count in UI_REFERENCES.items():
        content = (TARGET / relative).read_text(encoding="utf-8")
        actual = content.count("docs-ui")
        if actual != count:
            raise RuntimeError(
                f"UI reference verification failed in {relative}: "
                f"expected={count}, actual={actual}"
            )

    log("UI source references: PASS")

    changed_files = {
        "package.json",
        "tsconfig.json",
        *CORE_REFERENCES.keys(),
        *UI_REFERENCES.keys(),
    }

    for relative in source_files - changed_files:
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(
                f"Unmodified upstream file changed: {relative}"
            )

    log("Unmodified upstream files: PASS")

    if digest(SOURCE / "CHANGELOG.md") != digest(TARGET / "CHANGELOG.md"):
        raise RuntimeError("CHANGELOG was modified")

    log("CHANGELOG preserved: PASS")

    for relative in ("tsdown.config.ts", "vitest.config.ts"):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(f"Build/test configuration changed: {relative}")

    log("Build and test configuration preserved: PASS")

    if OLD_NAME in read_json(TARGET / "package.json").get("name", ""):
        raise RuntimeError("Old package identity remains in target manifest")


def verify_lockfile() -> None:
    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.is_file():
        raise RuntimeError("pnpm-lock.yaml does not exist")

    content = lockfile.read_text(encoding="utf-8")
    importer = "  packages/docs-typescript:"

    if importer not in content:
        raise RuntimeError(
            "Lockfile importer missing: packages/docs-typescript"
        )

    if "  fumadocs-dev/packages/typescript:" in content:
        raise RuntimeError(
            "Unexpected upstream package importer in lockfile"
        )

    log("Lockfile importer: PASS")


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
        line = line.rstrip("\n")
        log(line)

    code = process.wait()
    if code != 0:
        raise RuntimeError(
            f"Command failed with exit code {code}: {' '.join(command)}"
        )


def verify_upstream_unchanged(before: dict[str, str]) -> None:
    after_files = inventory(SOURCE)
    if after_files != set(before):
        raise RuntimeError("Upstream file inventory changed")

    for relative, old_digest in before.items():
        if digest(SOURCE / relative) != old_digest:
            raise RuntimeError(f"Upstream source was modified: {relative}")

    log("Upstream source preserved: PASS")


def main() -> None:
    log("=" * 72)
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    source_before = {
        relative: digest(SOURCE / relative)
        for relative in inventory(SOURCE)
    }

    log("[1/4] Preparing expected package contents")
    prepare_target()

    log("[2/4] Applying package identity and reference migration")
    apply_json("package.json", expected_manifest())
    apply_json("tsconfig.json", expected_tsconfig())

    for relative in sorted(set(CORE_REFERENCES) | set(UI_REFERENCES)):
        apply_text(relative)

    log("[3/4] Verifying migration")
    verify()
    verify_upstream_unchanged(source_before)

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
    except Exception as error:
        log(f"MIGRATION FAILED: {error}")
        sys.exit(1)
