
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/tailwind"
TARGET = ROOT / "packages/docs-tailwind"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-tailwind"
NEW_NAME = "docs-tailwind"

ALLOWED_CHANGES = {
    "package.json",
    "tsconfig.json",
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

    log("[2/4] Updating package identity and workspace dependency")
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

    log("[3/4] Updating TypeScript inheritance")
    tsconfig_path = TARGET / "tsconfig.json"
    docs-tsconfig = read_json(tsconfig_path)

    expected_extends = "docs-tsconfig/react-library.json"
    if tsconfig.get("extends") != expected_extends:
        raise RuntimeError(
            f"Unexpected docs-tsconfig inheritance: {tsconfig.get('extends')}"
        )

    docs-tsconfig["extends"] = "docs-tsconfig/react-library.json"
    write_json(tsconfig_path, docs-tsconfig)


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
    source_manifest = read_json(SOURCE / "package.json")

    if manifest.get("name") != NEW_NAME:
        raise RuntimeError("Package identity mismatch")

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
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        raise RuntimeError("TypeScript inheritance mismatch")

    for entry in (
        "src/index.ts",
        "src/typography/index.ts",
    ):
        if not (TARGET / entry).is_file():
            raise RuntimeError(f"Package entry point missing: {entry}")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("Package entry points: PASS")
    log("Complete source file integrity: PASS")


def main():
    log()
    log("Migration: docs-tailwind -> docs-tailwind")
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
