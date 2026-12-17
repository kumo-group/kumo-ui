
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/local-content"
TARGET = ROOT / "packages/docs-local-content"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/local-content"
NEW_NAME = "docs-local-content"

ALLOWED_CHANGES = {
    "package.json",
    "tsconfig.json",
    "src/source.ts",
    "src/dev/ws/react.ts",
    "test/source.test.ts",
}


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def replace_exact(content, old, new, expected=1):
    count = content.count(old)
    if count != expected:
        raise RuntimeError(
            f"Expected {expected} occurrence(s), found {count}: {old}"
        )
    return content.replace(old, new, expected)


def transform_manifest(source):
    manifest = json.loads(json.dumps(source))

    if manifest.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected package name: {manifest.get('name')}"
        )

    manifest["name"] = NEW_NAME

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps = manifest.get(section, {})

        for old, new in (
            ("fumadocs-core", "docs-core"),
            ("tsconfig", "docs-tsconfig"),
        ):
            if old not in deps:
                continue
            if new in deps:
                raise RuntimeError(
                    f"Both old and new dependencies exist: {section}/{old}"
                )
            deps[new] = deps.pop(old)

    return manifest


def transform_tsconfig(source):
    config = json.loads(json.dumps(source))

    if config.get("extends") != "tsconfig/base.json":
        raise RuntimeError(
            f"Unexpected TypeScript inheritance: {config.get('extends')}"
        )

    config["extends"] = "docs-tsconfig/base.json"
    return config


def transform_core_import(content):
    return replace_exact(
        content,
        "from 'fumadocs-core/source'",
        "from 'docs-core/source'",
        expected=1,
    )


def transform_react_import(content):
    return replace_exact(
        content,
        "from 'fumadocs-core/framework'",
        "from 'docs-core/framework'",
        expected=1,
    )


TEXT_TRANSFORMS = {
    "src/source.ts": transform_core_import,
    "src/dev/ws/react.ts": transform_react_import,
    "test/source.test.ts": transform_core_import,
}


def migrate():
    if not SOURCE.is_dir():
        raise RuntimeError(f"Source not found: {SOURCE}")

    if TARGET.exists():
        raise RuntimeError(
            f"Target already exists; refusing to overwrite: {TARGET}"
        )

    source_manifest = read_json(SOURCE / "package.json")
    if source_manifest.get("name") != OLD_NAME:
        raise RuntimeError("Source package identity mismatch")

    log("[1/4] Copying complete upstream package")
    import shutil
    shutil.copytree(SOURCE, TARGET)

    log("[2/4] Updating package identity and workspace dependencies")
    write_json(
        TARGET / "package.json",
        transform_manifest(source_manifest),
    )

    log("[3/4] Updating TypeScript inheritance and core imports")
    write_json(
        TARGET / "tsconfig.json",
        transform_tsconfig(read_json(SOURCE / "tsconfig.json")),
    )

    for relative, transform in TEXT_TRANSFORMS.items():
        original = (SOURCE / relative).read_text(encoding="utf-8")
        updated = transform(original)
        (TARGET / relative).write_text(updated, encoding="utf-8")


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

    expected_manifest = transform_manifest(
        read_json(SOURCE / "package.json")
    )
    if read_json(TARGET / "package.json") != expected_manifest:
        raise RuntimeError("Package manifest mismatch")

    expected_tsconfig = transform_tsconfig(
        read_json(SOURCE / "tsconfig.json")
    )
    if read_json(TARGET / "tsconfig.json") != expected_tsconfig:
        raise RuntimeError("TypeScript configuration mismatch")

    for relative, transform in TEXT_TRANSFORMS.items():
        expected = transform(
            (SOURCE / relative).read_text(encoding="utf-8")
        )
        actual = (TARGET / relative).read_text(encoding="utf-8")
        if actual != expected:
            raise RuntimeError(
                f"File differs beyond approved transformation: {relative}"
            )

    required = (
        "src/index.ts",
        "src/integration.ts",
        "src/source.ts",
        "src/storage.ts",
        "src/dev/vite/index.ts",
        "src/dev/ws/index.ts",
        "src/dev/ws/react.ts",
        "src/dev/ws/server.ts",
        "test/source.test.ts",
        "tsdown.config.ts",
        "vitest.config.ts",
    )

    for relative in required:
        if not (TARGET / relative).is_file():
            raise RuntimeError(f"Missing package file: {relative}")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("Core source imports: PASS")
    log("Core React imports: PASS")
    log("Test imports: PASS")
    log("Package exports and build configuration: PASS")
    log("Complete source file integrity: PASS")


def main():
    log()
    log("Migration: @fumadocs/local-content -> docs-local-content")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    migrate()
    verify()

    log("[4/4] Updating root pnpm lockfile")
    command = ["pnpm", "install", "--lockfile-only"]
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
        raise RuntimeError("pnpm install --lockfile-only failed")

    log("Migration result: SUCCESS")
    log(f"Source: {SOURCE.relative_to(ROOT)}")
    log(f"Target: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
