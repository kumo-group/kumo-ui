
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/python"
TARGET = ROOT / "packages/docs-python"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-python"
NEW_NAME = "docs-python"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "package.json",
    "pyproject.toml",
    "fumapy/__init__.py",
    "fumapy/mksource/__init__.py",
    "fumapy/mksource/document_module.py",
    "fumapy/mksource/json_encoder.py",
    "fumapy/mksource/models.py",
    "fumapy/mksource/simplify_docstring.py",
    "fumapy/mksource/utils.py",
    "src/badge.ts",
    "src/build.ts",
    "src/components/collapsible.tsx",
    "src/components/index.tsx",
    "src/convert.ts",
    "src/generated.ts",
    "src/index.ts",
    "src/plugin.tsx",
    "src/renderer.ts",
    "src/source.ts",
    "styles/preset.css",
    "test/__snapshots__/demo-GitInfo.mdx",
    "test/__snapshots__/demo-index.html",
    "test/__snapshots__/demo-index.mdx",
    "test/fixtures/demo.json",
    "test/index.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

CORE_REFERENCES = {
    "src/source.ts": 8,
    "src/build.ts": 1,
    "src/convert.ts": 1,
    "src/plugin.tsx": 1,
    "src/renderer.ts": 4,
    "src/components/index.tsx": 3,
    "test/index.test.ts": 1,
}

UI_REFERENCES = {
    "src/renderer.ts": 1,
    "src/components/index.tsx": 2,
}


def log(message: str) -> None:
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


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


def json_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def expected_manifest() -> str:
    data = read_json(SOURCE / "package.json")

    if data.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected upstream package name: {data.get('name')!r}"
        )

    data["name"] = NEW_NAME

    for section in ("devDependencies", "peerDependencies"):
        deps = data.get(section, {})

        for old, new in (
            ("docs-core", "docs-core"),
            ("docs-ui", "docs-ui"),
        ):
            if old in deps:
                if new in deps:
                    raise RuntimeError(
                        f"Both {old} and {new} exist in {section}"
                    )
                deps[new] = deps.pop(old)

    dev = data.get("devDependencies", {})
    if "docs-tsconfig" not in dev:
        raise RuntimeError("Missing docs-tsconfig devDependency")
    if "docs-tsconfig" in dev:
        raise RuntimeError("docs-tsconfig already exists in upstream")

    dev["docs-tsconfig"] = dev.pop("docs-tsconfig")

    return json_text(data)


def expected_tsconfig() -> str:
    text = (SOURCE / "tsconfig.json").read_text(encoding="utf-8")
    old = '"docs-tsconfig/react-library.json"'
    new = '"docs-tsconfig/react-library.json"'

    if text.count(old) != 1:
        raise RuntimeError(
            f"Unexpected docs-tsconfig extends count: {text.count(old)}"
        )

    return text.replace(old, new)


def replace_exact(text: str, old: str, new: str, count: int, path: str) -> str:
    actual = text.count(old)
    if actual != count:
        raise RuntimeError(
            f"Unexpected reference count in {path}: "
            f"{old!r}, expected={count}, actual={actual}"
        )
    return text.replace(old, new)


def expected_source_text(relative: str) -> str:
    text = (SOURCE / relative).read_text(encoding="utf-8")

    if relative in CORE_REFERENCES:
        text = replace_exact(
            text,
            "docs-core",
            "docs-core",
            CORE_REFERENCES[relative],
            relative,
        )

    if relative in UI_REFERENCES:
        text = replace_exact(
            text,
            "docs-ui",
            "docs-ui",
            UI_REFERENCES[relative],
            relative,
        )

    return text


def expected_content(relative: str) -> str | None:
    if relative == "package.json":
        return expected_manifest()

    if relative == "tsconfig.json":
        return expected_tsconfig()

    if relative in CORE_REFERENCES or relative in UI_REFERENCES:
        return expected_source_text(relative)

    return None


def prepare_target() -> None:
    if not SOURCE.is_dir():
        raise RuntimeError(f"Upstream package not found: {SOURCE}")

    actual = inventory(SOURCE)
    if actual != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - actual)
        extra = sorted(actual - EXPECTED_FILES)
        raise RuntimeError(
            f"Upstream file inventory mismatch\n"
            f"Missing: {missing}\nExtra: {extra}"
        )

    log(f"Upstream files: {len(actual)}")
    log("Upstream file inventory: PASS")

    # Validate all expected source transformations before copying.
    expected_manifest()
    expected_tsconfig()

    for relative in set(CORE_REFERENCES) | set(UI_REFERENCES):
        expected_source_text(relative)

    if TARGET.exists():
        target_files = inventory(TARGET)
        if target_files != EXPECTED_FILES:
            raise RuntimeError(
                "Target directory exists with unexpected file inventory; "
                "refusing to overwrite"
            )
        log(f"Existing target inventory: PASS ({len(target_files)} files)")
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        import shutil
        shutil.copytree(SOURCE, TARGET)
        log(f"Copied complete package to {TARGET}")


def apply_file(relative: str) -> None:
    expected = expected_content(relative)
    if expected is None:
        return

    source_text = (SOURCE / relative).read_text(encoding="utf-8")
    target_path = TARGET / relative
    current = target_path.read_text(encoding="utf-8")

    if current == expected:
        log(f"Already migrated: {relative}")
        return

    if current != source_text:
        raise RuntimeError(
            f"Refusing to overwrite unexpected target content: {relative}"
        )

    target_path.write_text(expected, encoding="utf-8")
    log(f"Migrated: {relative}")


def verify() -> None:
    if inventory(TARGET) != EXPECTED_FILES:
        raise RuntimeError("Target file inventory verification failed")
    log("File inventory: PASS")

    manifest = read_json(TARGET / "package.json")
    if manifest.get("name") != NEW_NAME:
        raise RuntimeError("Package identity verification failed")

    for section in ("devDependencies", "peerDependencies"):
        deps = manifest.get(section, {})
        if "docs-core" in deps or "docs-ui" in deps:
            raise RuntimeError(f"Old workspace dependency remains in {section}")

    dev = manifest.get("devDependencies", {})
    if "docs-tsconfig" in dev or "docs-tsconfig" not in dev:
        raise RuntimeError("TypeScript workspace dependency verification failed")

    log("Package identity and workspace dependencies: PASS")

    if (TARGET / "tsconfig.json").read_text(encoding="utf-8") != expected_tsconfig():
        raise RuntimeError("TypeScript configuration verification failed")
    log("TypeScript configuration: PASS")

    for relative in set(CORE_REFERENCES) | set(UI_REFERENCES):
        expected = expected_source_text(relative)
        actual = (TARGET / relative).read_text(encoding="utf-8")
        if actual != expected:
            raise RuntimeError(f"Source reference verification failed: {relative}")

    log("Core source references: PASS")
    log("UI source references: PASS")

    # All files not explicitly changed must remain byte-for-byte identical.
    changed = {
        "package.json",
        "tsconfig.json",
        *CORE_REFERENCES.keys(),
        *UI_REFERENCES.keys(),
    }

    for relative in EXPECTED_FILES - changed:
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(
                f"Unexpected modification to upstream file: {relative}"
            )

    log("Unmodified upstream files: PASS")

    if digest(SOURCE / "CHANGELOG.md") != digest(TARGET / "CHANGELOG.md"):
        raise RuntimeError("CHANGELOG was modified")
    log("CHANGELOG preserved: PASS")

    if digest(SOURCE / "pyproject.toml") != digest(TARGET / "pyproject.toml"):
        raise RuntimeError("Python project metadata was modified")
    log("Python project metadata preserved: PASS")

    if digest(SOURCE / "fumapy/__init__.py") != digest(TARGET / "fumapy/__init__.py"):
        raise RuntimeError("Python package source was modified")
    log("Python package source preserved: PASS")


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
    if not lockfile.is_file():
        raise RuntimeError("pnpm-lock.yaml not found")

    text = lockfile.read_text(encoding="utf-8")
    importer = "packages/docs-python:"

    if importer not in text:
        raise RuntimeError(f"Lockfile importer not found: {importer}")

    log("Lockfile importer: PASS")


def main() -> None:
    log("=" * 72)
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    log("[1/4] Preparing expected package contents")
    prepare_target()

    log("[2/4] Applying migration")
    changed = {
        "package.json",
        "tsconfig.json",
        *CORE_REFERENCES.keys(),
        *UI_REFERENCES.keys(),
    }
    for relative in sorted(changed):
        apply_file(relative)

    log("[3/4] Verifying migration")
    verify()

    log("[4/4] Updating pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])
    verify_lockfile()

    log("")
    log(f"SUCCESS: {OLD_NAME} -> {NEW_NAME}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
