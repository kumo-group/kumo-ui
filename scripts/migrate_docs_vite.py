
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/vite"
TARGET = ROOT / "packages/docs-vite"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-vite"
NEW_NAME = "docs-vite"

ALLOWED_CHANGES = {
    "package.json",
    "tsconfig.json",
    "src/index.ts",
    "test/index.test.ts",
}

OLD_DETECTION = (
    "if (name.startsWith('@fumadocs/') || name.startsWith('fumadocs-')) return true;"
)
NEW_DETECTION = (
    "if (name.startsWith('@fumadocs/') || "
    "name.startsWith('fumadocs-') || name.startsWith('docs-')) return true;"
)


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
        raise RuntimeError(f"Command failed: {command}")


def migrate():
    if not SOURCE.is_dir():
        raise RuntimeError(f"Source not found: {SOURCE}")

    if TARGET.exists():
        raise RuntimeError(
            f"Target already exists; refusing to overwrite: {TARGET}"
        )

    source_manifest = read_json(SOURCE / "package.json")
    if source_manifest.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected source package name: {source_manifest.get('name')}"
        )

    log("[1/5] Copying complete upstream package")
    shutil.copytree(SOURCE, TARGET)

    log("[2/5] Updating package identity and workspace dependency")
    manifest_path = TARGET / "package.json"
    manifest = read_json(manifest_path)
    manifest["name"] = NEW_NAME

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = manifest.get(section, {})
        if "docs-tsconfig" in dependencies:
            dependencies["docs-tsconfig"] = dependencies.pop("docs-tsconfig")

    write_json(manifest_path, manifest)

    log("[3/5] Updating TypeScript inheritance")
    tsconfig_path = TARGET / "tsconfig.json"
    docs-tsconfig = read_json(tsconfig_path)

    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        raise RuntimeError(
            f"Unexpected TypeScript inheritance: {tsconfig.get('extends')}"
        )

    docs-tsconfig["extends"] = "docs-tsconfig/react-library.json"
    write_json(tsconfig_path, docs-tsconfig)

    log("[4/5] Updating framework package detection")
    index_path = TARGET / "src/index.ts"
    index_content = index_path.read_text(encoding="utf-8")

    if index_content.count(OLD_DETECTION) != 1:
        raise RuntimeError(
            "Expected framework detection expression not found exactly once"
        )

    index_path.write_text(
        index_content.replace(OLD_DETECTION, NEW_DETECTION, 1),
        encoding="utf-8",
    )

    test_path = TARGET / "test/index.test.ts"
    test_content = test_path.read_text(encoding="utf-8")

    if "fumadocs-fixture" not in test_content:
        raise RuntimeError("Expected test fixture name not found")

    test_path.write_text(
        test_content.replace("fumadocs-fixture", "docs-fixture"),
        encoding="utf-8",
    )


def verify():
    log("Verifying package structure and content")

    source_files = {
        p.relative_to(SOURCE).as_posix()
        for p in SOURCE.rglob("*")
        if p.is_file()
    }
    target_files = {
        p.relative_to(TARGET).as_posix()
        for p in TARGET.rglob("*")
        if p.is_file()
    }

    if source_files != target_files:
        raise RuntimeError(
            "File structure mismatch: "
            f"missing={sorted(source_files - target_files)}, "
            f"extra={sorted(target_files - source_files)}"
        )

    for relative in sorted(source_files - ALLOWED_CHANGES):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(f"File content mismatch: {relative}")

    source_manifest = read_json(SOURCE / "package.json")
    manifest = read_json(TARGET / "package.json")

    expected_manifest = dict(source_manifest)
    expected_manifest["name"] = NEW_NAME

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = dict(expected_manifest.get(section, {}))
        if "docs-tsconfig" in dependencies:
            dependencies["docs-tsconfig"] = dependencies.pop("docs-tsconfig")
        if section in expected_manifest:
            expected_manifest[section] = dependencies

    if manifest != expected_manifest:
        raise RuntimeError("Package manifest differs beyond approved changes")

    docs-tsconfig = read_json(TARGET / "tsconfig.json")
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        raise RuntimeError("TypeScript inheritance mismatch")

    index_content = (TARGET / "src/index.ts").read_text(encoding="utf-8")
    if NEW_DETECTION not in index_content:
        raise RuntimeError("New docs-* framework detection missing")

    if OLD_DETECTION in index_content:
        raise RuntimeError("Old framework detection expression remains")

    test_content = (TARGET / "test/index.test.ts").read_text(encoding="utf-8")
    if "docs-fixture" not in test_content:
        raise RuntimeError("Renamed test fixture missing")

    if "fumadocs-fixture" in test_content:
        raise RuntimeError("Old test fixture name remains")

    for entry in (
        "src/index.ts",
        "vitefu/index.ts",
        "test/index.test.ts",
        "tsdown.config.ts",
        "vitest.config.ts",
    ):
        if not (TARGET / entry).is_file():
            raise RuntimeError(f"Expected package file missing: {entry}")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("docs-* framework detection: PASS")
    log("Test fixture migration: PASS")
    log("Complete source file integrity: PASS")


def main():
    log()
    log("Migration: docs-vite -> docs-vite")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    migrate()
    verify()

    log("[5/5] Updating root pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])

    log("Migration result: SUCCESS")
    log(f"Source: {SOURCE.relative_to(ROOT)}")
    log(f"Target: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
