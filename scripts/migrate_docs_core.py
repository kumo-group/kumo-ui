
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/core"
TARGET = ROOT / "packages/docs-core"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-core"
NEW_NAME = "docs-core"

ALLOWED_CHANGES = {
    "package.json",
    "tsconfig.json",
    "README.md",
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

    log("[1/4] Copying complete upstream package")
    shutil.copytree(SOURCE, TARGET)

    log("[2/4] Updating package identity and workspace dependencies")
    manifest_path = TARGET / "package.json"
    manifest = read_json(manifest_path)
    manifest["name"] = NEW_NAME

    dependency_mapping = {
        "docs-image-size": "docs-image-size",
        "docs-oxc-wasm": "docs-oxc-wasm",
        "docs-tsconfig": "docs-tsconfig",
    }

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = manifest.get(section, {})
        for old, new in dependency_mapping.items():
            if old in dependencies:
                if new in dependencies:
                    raise RuntimeError(
                        f"Both old and new dependency exist: {section}/{old}"
                    )
                dependencies[new] = dependencies.pop(old)

    write_json(manifest_path, manifest)

    log("[3/4] Updating TypeScript inheritance and README")

    tsconfig_path = TARGET / "tsconfig.json"
    docs-tsconfig = read_json(tsconfig_path)

    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        raise RuntimeError(
            f"Unexpected TypeScript inheritance: {tsconfig.get('extends')}"
        )

    docs-tsconfig["extends"] = "docs-tsconfig/react-library.json"
    write_json(tsconfig_path, docs-tsconfig)

    readme_path = TARGET / "README.md"
    readme = readme_path.read_text(encoding="utf-8")

    replacements = {
        "# Fumadocs Core": "# Kumo Docs Core",
        "The core library for Fumadocs.": "The core library for Kumo Docs.",
    }

    for old, new in replacements.items():
        if readme.count(old) != 1:
            raise RuntimeError(
                f"README expected exactly one occurrence: {old}"
            )
        readme = readme.replace(old, new, 1)

    readme_path.write_text(readme, encoding="utf-8")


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

    expected = json.loads(json.dumps(source_manifest))
    expected["name"] = NEW_NAME

    dependency_mapping = {
        "docs-image-size": "docs-image-size",
        "docs-oxc-wasm": "docs-oxc-wasm",
        "docs-tsconfig": "docs-tsconfig",
    }

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = expected.get(section, {})
        for old, new in dependency_mapping.items():
            if old in dependencies:
                dependencies[new] = dependencies.pop(old)

    if manifest != expected:
        raise RuntimeError(
            "Package manifest differs beyond approved changes"
        )

    docs-tsconfig = read_json(TARGET / "tsconfig.json")
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        raise RuntimeError("TypeScript inheritance mismatch")

    for entry in (
        "src/server.ts",
        "src/source/index.ts",
        "src/search/index.ts",
        "src/mdx-plugins/index.ts",
        "tsdown.config.ts",
        "vitest.config.ts",
        "scripts/generate-languages.ts",
        "test/index.test.ts",
    ):
        if not (TARGET / entry).is_file():
            raise RuntimeError(f"Expected package file missing: {entry}")

    readme = (TARGET / "README.md").read_text(encoding="utf-8")
    if "# Kumo Docs Core" not in readme:
        raise RuntimeError("README title migration failed")
    if "The core library for Kumo Docs." not in readme:
        raise RuntimeError("README description migration failed")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("Package entry points: PASS")
    log("Build and test configuration: PASS")
    log("README references: PASS")
    log("Complete source file integrity: PASS")


def main():
    log()
    log("Migration: docs-core -> docs-core")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    migrate()
    verify()

    log("[4/4] Updating root pnpm lockfile")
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
