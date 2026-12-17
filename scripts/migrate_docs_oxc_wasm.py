
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/oxc-wasm"
TARGET = ROOT / "packages/docs-oxc-wasm"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-oxc-wasm"
NEW_NAME = "docs-oxc-wasm"

ALLOWED_CHANGES = {
    "package.json",
    "tsconfig.json",
    "README.md",
}


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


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


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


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

    log("[1/5] Copying complete package, including WASM and Rust files")
    shutil.copytree(SOURCE, TARGET)

    log("[2/5] Updating package identity")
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

    if tsconfig.get("extends") != "docs-tsconfig/base.json":
        raise RuntimeError(
            f"Unexpected docs-tsconfig inheritance: {tsconfig.get('extends')}"
        )

    docs-tsconfig["extends"] = "docs-tsconfig/base.json"
    write_json(tsconfig_path, docs-tsconfig)

    log("[4/5] Updating package README")
    readme_path = TARGET / "README.md"
    readme = readme_path.read_text(encoding="utf-8")

    if OLD_NAME not in readme:
        raise RuntimeError("Expected package name not found in README")

    readme = readme.replace(OLD_NAME, NEW_NAME)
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

    manifest = read_json(TARGET / "package.json")
    if manifest.get("name") != NEW_NAME:
        raise RuntimeError("Package identity mismatch")

    source_manifest = read_json(SOURCE / "package.json")
    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        expected = dict(source_manifest.get(section, {}))
        if "docs-tsconfig" in expected:
            expected["docs-tsconfig"] = expected.pop("docs-tsconfig")

        if manifest.get(section, {}) != expected:
            raise RuntimeError(f"{section} mismatch")

    docs-tsconfig = read_json(TARGET / "tsconfig.json")
    if tsconfig.get("extends") != "docs-tsconfig/base.json":
        raise RuntimeError("TypeScript inheritance mismatch")

    readme = (TARGET / "README.md").read_text(encoding="utf-8")
    if OLD_NAME in readme or NEW_NAME not in readme:
        raise RuntimeError("README package reference mismatch")

    if not (TARGET / "oxc.wasm").is_file():
        raise RuntimeError("WASM binary missing")

    if not (TARGET / "Cargo.toml").is_file():
        raise RuntimeError("Cargo.toml missing")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("README references: PASS")
    log("WASM binary: PASS")
    log("Rust project files: PASS")
    log("Complete source file integrity: PASS")


def main():
    log()
    log("Migration: docs-oxc-wasm -> docs-oxc-wasm")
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
