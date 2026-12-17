
#!/usr/bin/env python3

from pathlib import Path
import hashlib
import json
import subprocess
import sys
from datetime import datetime
import shutil

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/image-size"
TARGET = ROOT / "packages/docs-image-size"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-image-size"
NEW_NAME = "docs-image-size"

ALLOWED_CHANGES = {"package.json", "tsconfig.json"}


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
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed ({result.returncode}): {' '.join(command)}"
        )


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_package():
    if not SOURCE.is_dir():
        raise RuntimeError(f"Source package not found: {SOURCE}")

    if TARGET.exists():
        log("Target already exists; refusing to overwrite.")
        return

    source_manifest = load_json(SOURCE / "package.json")
    if source_manifest.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected source package name: {source_manifest.get('name')}"
        )

    log("[1/5] Copying complete upstream package")
    shutil.copytree(SOURCE, TARGET)

    log("[2/5] Updating package identity")
    manifest_path = TARGET / "package.json"
    manifest = load_json(manifest_path)
    manifest["name"] = NEW_NAME

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        dependencies = manifest.get(section, {})
        if "docs-tsconfig" in dependencies:
            dependencies["docs-tsconfig"] = dependencies.pop("docs-tsconfig")

    save_json(manifest_path, manifest)

    log("[3/5] Updating TypeScript configuration")
    tsconfig_path = TARGET / "tsconfig.json"
    docs-tsconfig = load_json(tsconfig_path)
    if tsconfig.get("extends") != "docs-tsconfig/base.json":
        raise RuntimeError(
            f"Unexpected docs-tsconfig extends: {tsconfig.get('extends')}"
        )
    docs-tsconfig["extends"] = "docs-tsconfig/base.json"
    save_json(tsconfig_path, docs-tsconfig)


def verify_package():
    log("[4/5] Verifying copied package")

    source_manifest = load_json(SOURCE / "package.json")
    target_manifest = load_json(TARGET / "package.json")

    if target_manifest.get("name") != NEW_NAME:
        raise RuntimeError("Target package name mismatch")

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        source_deps = source_manifest.get(section, {})
        target_deps = target_manifest.get(section, {})
        expected = dict(source_deps)

        if "docs-tsconfig" in expected:
            expected["docs-tsconfig"] = expected.pop("docs-tsconfig")

        if target_deps != expected:
            raise RuntimeError(f"{section} mismatch")

    target_tsconfig = load_json(TARGET / "tsconfig.json")
    if target_tsconfig.get("extends") != "docs-tsconfig/base.json":
        raise RuntimeError("docs-tsconfig inheritance mismatch")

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
        missing = sorted(source_files - target_files)
        extra = sorted(target_files - source_files)
        raise RuntimeError(
            f"File list mismatch; missing={missing}, extra={extra}"
        )

    for relative in sorted(source_files - ALLOWED_CHANGES):
        if sha256(SOURCE / relative) != sha256(TARGET / relative):
            raise RuntimeError(f"File content mismatch: {relative}")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("Complete source file integrity: PASS")


def main():
    log()
    log("Migration: docs-image-size -> docs-image-size")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    prepare_package()
    verify_package()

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
