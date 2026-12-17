
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/sanity"
TARGET = ROOT / "packages/docs-sanity"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/sanity"
NEW_NAME = "docs-sanity"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "package.json",
    "registry/accordion.component.tsx",
    "registry/accordion.ts",
    "registry/base.component.tsx",
    "registry/base.ts",
    "registry/files.component.tsx",
    "registry/files.ts",
    "registry/index.ts",
    "registry/steps.component.tsx",
    "registry/steps.ts",
    "registry/tabs.component.tsx",
    "registry/tabs.ts",
    "src/client.ts",
    "src/index.ts",
    "src/press.tsx",
    "test/press.test.tsx",
    "test/source.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

CORE_REFERENCES = {
    "src/client.ts": 1,
    "src/index.ts": 3,
    "src/press.tsx": 2,
    "registry/base.component.tsx": 1,
    "test/press.test.tsx": 2,
    "test/source.test.ts": 1,
}

UI_REFERENCES = {
    "registry/accordion.component.tsx": 1,
    "registry/base.component.tsx": 4,
    "registry/files.component.tsx": 1,
    "registry/steps.component.tsx": 1,
    "registry/tabs.component.tsx": 1,
}

REGISTRY_REFERENCES = {
    "registry/index.ts": {
        "'fumadocs-core'": "'docs-core'",
        "'fumadocs-ui'": "'docs-ui'",
    }
}


def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as file:
        file.write(message + "\n")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(directory: Path) -> set[str]:
    return {
        path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file()
    }


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def expected_manifest(source: dict) -> dict:
    result = json.loads(json.dumps(source))

    if result.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected source package name: {result.get('name')}"
        )

    result["name"] = NEW_NAME

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        dependencies = result.get(section, {})

        for old, new in (
            ("fumadocs-core", "docs-core"),
            ("fumadocs-ui", "docs-ui"),
            ("tsconfig", "docs-tsconfig"),
        ):
            if old in dependencies:
                dependencies[new] = dependencies.pop(old)

    return result


def expected_tsconfig(source: dict) -> dict:
    result = json.loads(json.dumps(source))

    if result.get("extends") != "tsconfig/react-library.json":
        raise RuntimeError(
            f"Unexpected tsconfig extends: {result.get('extends')}"
        )

    result["extends"] = "docs-tsconfig/react-library.json"
    return result


def expected_text(relative: str, original: str) -> str:
    result = original

    if relative in CORE_REFERENCES:
        count = result.count("fumadocs-core")
        expected = CORE_REFERENCES[relative]

        if count != expected:
            raise RuntimeError(
                f"{relative}: fumadocs-core expected {expected}, got {count}"
            )

        result = result.replace("fumadocs-core", "docs-core")

    if relative in UI_REFERENCES:
        count = result.count("fumadocs-ui")
        expected = UI_REFERENCES[relative]

        if count != expected:
            raise RuntimeError(
                f"{relative}: fumadocs-ui expected {expected}, got {count}"
            )

        result = result.replace("fumadocs-ui", "docs-ui")

    for old, new in REGISTRY_REFERENCES.get(relative, {}).items():
        count = result.count(old)

        if count != 1:
            raise RuntimeError(
                f"{relative}: {old} expected 1 occurrence, got {count}"
            )

        result = result.replace(old, new)

    return result


def prepare_target() -> None:
    if not SOURCE.is_dir():
        raise RuntimeError(f"Source directory does not exist: {SOURCE}")

    actual = inventory(SOURCE)

    if actual != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - actual)
        extra = sorted(actual - EXPECTED_FILES)

        raise RuntimeError(
            "Source inventory mismatch.\n"
            f"Missing: {missing}\n"
            f"Extra: {extra}"
        )

    manifest = read_json(SOURCE / "package.json")
    expected_manifest(manifest)

    tsconfig = read_json(SOURCE / "tsconfig.json")
    expected_tsconfig(tsconfig)

    # Validate every expected source reference before copying.
    for relative in set(CORE_REFERENCES) | set(UI_REFERENCES) | set(
        REGISTRY_REFERENCES
    ):
        expected_text(
            relative,
            (SOURCE / relative).read_text(encoding="utf-8"),
        )

    if TARGET.exists():
        target_files = inventory(TARGET)

        if target_files != EXPECTED_FILES:
            raise RuntimeError(
                "Target directory already exists with a different inventory. "
                "Refusing to overwrite."
            )

        log("Target directory exists; checking its contents.")
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE, TARGET)
        log(f"Copied complete package to {TARGET}")


def apply_json(relative: str, transform) -> None:
    source_path = SOURCE / relative
    target_path = TARGET / relative

    source_data = read_json(source_path)
    expected = transform(source_data)
    current = read_json(target_path)

    if current == expected:
        log(f"Already migrated: {relative}")
        return

    if current != source_data:
        raise RuntimeError(
            f"{relative} differs from both upstream and expected result. "
            "Refusing to overwrite."
        )

    write_json(target_path, expected)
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
        raise RuntimeError(
            f"{relative} differs from both upstream and expected result. "
            "Refusing to overwrite."
        )

    target_path.write_text(expected, encoding="utf-8")
    log(f"Migrated: {relative}")


def verify() -> None:
    source_files = inventory(SOURCE)
    target_files = inventory(TARGET)

    if source_files != target_files:
        raise RuntimeError("File inventory verification failed.")

    log("File inventory: PASS")

    manifest = read_json(TARGET / "package.json")
    expected = expected_manifest(read_json(SOURCE / "package.json"))

    if manifest != expected:
        raise RuntimeError("Package metadata verification failed.")

    if manifest["name"] != NEW_NAME:
        raise RuntimeError("Package identity verification failed.")

    log("Package metadata: PASS")

    tsconfig = read_json(TARGET / "tsconfig.json")
    expected_config = expected_tsconfig(read_json(SOURCE / "tsconfig.json"))

    if tsconfig != expected_config:
        raise RuntimeError("TypeScript configuration verification failed.")

    log("TypeScript configuration: PASS")

    for relative in set(CORE_REFERENCES) | set(UI_REFERENCES) | set(
        REGISTRY_REFERENCES
    ):
        source_text = (SOURCE / relative).read_text(encoding="utf-8")
        target_text = (TARGET / relative).read_text(encoding="utf-8")

        if target_text != expected_text(relative, source_text):
            raise RuntimeError(
                f"Reference verification failed: {relative}"
            )

    log("Core/UI/registry references: PASS")

    changed_files = (
        {"package.json", "tsconfig.json"}
        | set(CORE_REFERENCES)
        | set(UI_REFERENCES)
        | set(REGISTRY_REFERENCES)
    )

    for relative in sorted(source_files - changed_files):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(
                f"Unexpected modification to upstream file: {relative}"
            )

    log("Unmodified upstream files: PASS")

    for relative in ("CHANGELOG.md",):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(f"{relative} must remain unchanged.")

    log("CHANGELOG: PASS")


def run(command: list[str]) -> None:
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
        raise RuntimeError(
            f"Command failed with exit code {result.returncode}: {command}"
        )


def verify_lockfile() -> None:
    lockfile = ROOT / "pnpm-lock.yaml"

    if not lockfile.exists():
        raise RuntimeError("pnpm-lock.yaml does not exist.")

    content = lockfile.read_text(encoding="utf-8")

    if "packages/docs-sanity:" not in content:
        raise RuntimeError(
            "Lockfile importer packages/docs-sanity was not found."
        )

    log("Lockfile importer: PASS")


def main() -> int:
    log("")
    log("=" * 72)
    log("Migration: @fumadocs/sanity -> docs-sanity")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    log("[1/4] Preparing expected package contents")
    prepare_target()

    log("[2/4] Applying migration")
    apply_json("package.json", expected_manifest)
    apply_json("tsconfig.json", expected_tsconfig)

    for relative in sorted(
        set(CORE_REFERENCES) | set(UI_REFERENCES) | set(REGISTRY_REFERENCES)
    ):
        apply_text(relative)

    log("[3/4] Verifying migration")
    verify()

    log("[4/4] Updating pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])
    verify_lockfile()

    log("")
    log("SUCCESS: @fumadocs/sanity -> docs-sanity")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        log(f"ERROR: {error}")
        raise SystemExit(1)
