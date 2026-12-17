#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/local-md"
TARGET = ROOT / "packages/docs-local-md"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/local-md"
NEW_NAME = "docs-local-md"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "package.json",
    "src/bin.ts",
    "src/client.ts",
    "src/dev/react-client.ts",
    "src/dev/vite.ts",
    "src/dev/ws.ts",
    "src/eval-estree-expression/LICENSE",
    "src/eval-estree-expression/index.ts",
    "src/index.ts",
    "src/js/executor-native.ts",
    "src/js/executor-virtual.ts",
    "src/js/executor.ts",
    "src/md/compiler.ts",
    "src/md/renderer.ts",
    "src/md/utils.ts",
    "test/fixtures/expressions.compiler.json",
    "test/fixtures/expressions.mdx",
    "test/fixtures/expressions.renderer.json",
    "test/fixtures/expressions.renderer.native.json",
    "test/fixtures/jsx.compiler.json",
    "test/fixtures/jsx.mdx",
    "test/fixtures/jsx.renderer.json",
    "test/fixtures/jsx.renderer.native.json",
    "test/fixtures/rich.compiler.json",
    "test/fixtures/rich.md",
    "test/fixtures/rich.renderer.json",
    "test/fixtures/rich.renderer.native.json",
    "test/fixtures/simple.compiler.json",
    "test/fixtures/simple.md",
    "test/fixtures/simple.renderer.json",
    "test/fixtures/simple.renderer.native.json",
    "test/index.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

CORE_COUNTS = {
    "src/index.ts": 2,
    "src/md/compiler.ts": 9,
    "src/md/renderer.ts": 4,
    "test/index.test.ts": 2,
}

LOCAL_CONTENT_COUNTS = {
    "src/bin.ts": 1,
    "src/dev/react-client.ts": 1,
    "src/dev/vite.ts": 2,
    "src/dev/ws.ts": 2,
    "src/index.ts": 2,
}

MODIFIED_FILES = {
    "package.json",
    "tsconfig.json",
    *CORE_COUNTS.keys(),
    *LOCAL_CONTENT_COUNTS.keys(),
}


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_bytes(data):
    return (
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")


def replace_exact(content, old, new, expected):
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

    replacements = {
        "dependencies": {
            "@fumadocs/local-content": "docs-local-content",
        },
        "devDependencies": {
            "fumadocs-core": "docs-core",
            "tsconfig": "docs-tsconfig",
        },
        "peerDependencies": {
            "fumadocs-core": "docs-core",
        },
    }

    for section, mapping in replacements.items():
        deps = manifest.get(section, {})

        for old, new in mapping.items():
            if old not in deps:
                raise RuntimeError(
                    f"Missing dependency: {section}/{old}"
                )

            if new in deps:
                raise RuntimeError(
                    f"Conflicting dependency: {section}/{new}"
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


def transform_text(relative, content):
    if relative in CORE_COUNTS:
        content = replace_exact(
            content,
            "fumadocs-core",
            "docs-core",
            CORE_COUNTS[relative],
        )

    if relative in LOCAL_CONTENT_COUNTS:
        content = replace_exact(
            content,
            "@fumadocs/local-content",
            "docs-local-content",
            LOCAL_CONTENT_COUNTS[relative],
        )

    return content


def expected_bytes(relative):
    source_path = SOURCE / relative

    if relative == "package.json":
        return json_bytes(transform_manifest(read_json(source_path)))

    if relative == "tsconfig.json":
        return json_bytes(transform_tsconfig(read_json(source_path)))

    if relative in CORE_COUNTS or relative in LOCAL_CONTENT_COUNTS:
        content = source_path.read_text(encoding="utf-8")
        return transform_text(relative, content).encode("utf-8")

    return source_path.read_bytes()


def source_inventory():
    return {
        p.relative_to(SOURCE).as_posix()
        for p in SOURCE.rglob("*")
        if p.is_file()
    }


def verify_source():
    if not SOURCE.is_dir():
        raise RuntimeError(f"Source not found: {SOURCE}")

    actual = source_inventory()

    if actual != EXPECTED_FILES:
        raise RuntimeError(
            "Upstream inventory mismatch: "
            f"missing={sorted(EXPECTED_FILES - actual)}, "
            f"unexpected={sorted(actual - EXPECTED_FILES)}"
        )

    manifest = read_json(SOURCE / "package.json")

    if manifest.get("name") != OLD_NAME:
        raise RuntimeError("Upstream package identity mismatch")

    for relative, expected in CORE_COUNTS.items():
        content = (SOURCE / relative).read_text(encoding="utf-8")

        if content.count("fumadocs-core") != expected:
            raise RuntimeError(
                f"Unexpected Core reference count: {relative}"
            )

    for relative, expected in LOCAL_CONTENT_COUNTS.items():
        content = (SOURCE / relative).read_text(encoding="utf-8")

        if content.count("@fumadocs/local-content") != expected:
            raise RuntimeError(
                f"Unexpected local-content reference count: {relative}"
            )

    log(f"Upstream files: {len(actual)}")


def prepare_target():
    if not TARGET.exists():
        log("[2/4] Copying upstream package")
        shutil.copytree(SOURCE, TARGET)
        return

    log("[2/4] Checking existing target without overwriting")

    actual = {
        p.relative_to(TARGET).as_posix()
        for p in TARGET.rglob("*")
        if p.is_file()
    }

    if actual != EXPECTED_FILES:
        raise RuntimeError(
            "Target inventory mismatch: "
            f"missing={sorted(EXPECTED_FILES - actual)}, "
            f"unexpected={sorted(actual - EXPECTED_FILES)}"
        )

    for relative in sorted(EXPECTED_FILES):
        current = (TARGET / relative).read_bytes()
        original = (SOURCE / relative).read_bytes()
        expected = expected_bytes(relative)

        if current not in (original, expected):
            raise RuntimeError(
                f"Target contains unexpected changes; refusing to overwrite: "
                f"{relative}"
            )


def migrate_files():
    for relative in sorted(MODIFIED_FILES):
        target_path = TARGET / relative
        original = (SOURCE / relative).read_bytes()
        expected = expected_bytes(relative)
        current = target_path.read_bytes()

        if current == expected:
            continue

        if current != original:
            raise RuntimeError(
                f"Refusing to overwrite modified file: {relative}"
            )

        target_path.write_bytes(expected)


def verify():
    log("[3/4] Verifying migration")

    actual = {
        p.relative_to(TARGET).as_posix()
        for p in TARGET.rglob("*")
        if p.is_file()
    }

    if actual != EXPECTED_FILES:
        raise RuntimeError("Target file inventory verification failed")

    for relative in sorted(EXPECTED_FILES):
        actual_bytes = (TARGET / relative).read_bytes()

        if actual_bytes != expected_bytes(relative):
            raise RuntimeError(
                f"Content verification failed: {relative}"
            )

    manifest = read_json(TARGET / "package.json")

    if manifest.get("name") != NEW_NAME:
        raise RuntimeError("Package identity verification failed")

    if "docs-local-content" not in manifest["dependencies"]:
        raise RuntimeError("local-content dependency verification failed")

    if "docs-core" not in manifest["devDependencies"]:
        raise RuntimeError("Core devDependency verification failed")

    if "docs-core" not in manifest["peerDependencies"]:
        raise RuntimeError("Core peerDependency verification failed")

    tsconfig = read_json(TARGET / "tsconfig.json")

    if tsconfig.get("extends") != "docs-tsconfig/base.json":
        raise RuntimeError("TypeScript configuration verification failed")

    for relative in sorted(EXPECTED_FILES - MODIFIED_FILES):
        if digest((SOURCE / relative).read_bytes()) != digest(
            (TARGET / relative).read_bytes()
        ):
            raise RuntimeError(
                f"Upstream file was modified: {relative}"
            )

    log("File inventory: PASS")
    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Core source and test references: PASS")
    log("local-content source references: PASS")
    log("CHANGELOG preserved: PASS")
    log("Test fixtures preserved: PASS")
    log("Build and test configuration preserved: PASS")
    log("Unmodified upstream files: PASS")


def update_lockfile():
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

    lockfile = ROOT / "pnpm-lock.yaml"

    if not lockfile.is_file():
        raise RuntimeError("Root pnpm-lock.yaml not found")

    lock_text = lockfile.read_text(encoding="utf-8")

    if "packages/docs-local-md:" not in lock_text:
        raise RuntimeError("Lockfile importer verification failed")

    log("Lockfile importer: PASS")


def main():
    log()
    log("Migration: @fumadocs/local-md -> docs-local-md")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    verify_source()
    prepare_target()
    migrate_files()
    verify()
    update_lockfile()

    log("Migration result: SUCCESS")
    log(f"Source: {SOURCE.relative_to(ROOT)}")
    log(f"Target: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)