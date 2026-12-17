#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/obsidian"
TARGET = ROOT / "packages/docs-obsidian"
LOG = ROOT / "1.txt"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "README.md",
    "css/preset.css",
    "package.json",
    "src/bin.ts",
    "src/build-resolver.ts",
    "src/build-storage.ts",
    "src/client.ts",
    "src/dev/vite.ts",
    "src/dev/ws.ts",
    "src/index.ts",
    "src/press.ts",
    "src/remark/index.ts",
    "src/remark/remark-block-id.ts",
    "src/remark/remark-convert.ts",
    "src/remark/remark-obsidian-comment.ts",
    "src/remark/remark-wikilinks.ts",
    "src/renderer.ts",
    "src/source.ts",
    "src/ui/icons.tsx",
    "src/ui/index.tsx",
    "src/utils/flatten-node.ts",
    "src/utils/get-refs.ts",
    "src/utils/mdast-create.ts",
    "src/utils/mdast-replace.ts",
    "src/utils/mdast-separate.ts",
    "src/utils/mdast-walk.ts",
    "src/utils/schema.ts",
    "src/utils/slash.ts",
    "test/fixtures/Welcome.md",
    "test/fixtures/Xmas.png",
    "test/fixtures/create a link.md",
    "test/fixtures/hello world.md",
    "test/index.test.ts",
    "test/press.test.tsx",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

# (原文, 迁移后文本, 预期出现次数)
REPLACEMENTS = {
    "package.json": [
        ('"name": "fumadocs-obsidian"',
         '"name": "docs-obsidian"', 1),
        ('"fumadocs-obsidian": "./dist/bin.js"',
         '"docs-obsidian": "./dist/bin.js"', 1),
        ('"@fumadocs/local-content": "workspace:*"',
         '"docs-local-content": "workspace:*"', 1),
        ('"fumadocs-core":',
         '"docs-core":', 2),
        ('"tsconfig": "workspace:*"',
         '"docs-tsconfig": "workspace:*"', 1),
    ],
    "tsconfig.json": [
        ('"tsconfig/react-library.json"',
         '"docs-tsconfig/react-library.json"', 1),
    ],
    "src/bin.ts": [
        ("'@fumadocs/local-content/dev/ws/server'",
         "'docs-local-content/dev/ws/server'", 1),
        ("name: 'fumadocs-obsidian'",
         "name: 'docs-obsidian'", 1),
    ],
    "src/build-storage.ts": [
        ("'fumadocs-core/content/md/frontmatter'",
         "'docs-core/content/md/frontmatter'", 1),
    ],
    "src/dev/vite.ts": [
        ("'@fumadocs/local-content/",
         "'docs-local-content/", 2),
    ],
    "src/dev/ws.ts": [
        ("'@fumadocs/local-content/",
         "'docs-local-content/", 2),
    ],
    "src/press.ts": [
        ("'fumadocs-core/",
         "'docs-core/", 2),
    ],
    "src/remark/remark-block-id.ts": [
        ("'fumadocs-core/",
         "'docs-core/", 1),
    ],
    "src/remark/remark-convert.ts": [
        ("'fumadocs-core/",
         "'docs-core/", 1),
    ],
    "src/remark/remark-wikilinks.ts": [
        ("'fumadocs-core/",
         "'docs-core/", 1),
    ],
    "src/renderer.ts": [
        ("'fumadocs-core/",
         "'docs-core/", 3),
        ("fumadocs-obsidian/client",
         "docs-obsidian/client", 1),
    ],
    "src/source.ts": [
        ("'@fumadocs/local-content'",
         "'docs-local-content'", 1),
        ("'fumadocs-core/",
         "'docs-core/", 9),
        ("fumadocs-obsidian",
         "docs-obsidian", 4),
    ],
    "test/index.test.ts": [
        ("'fumadocs-core/",
         "'docs-core/", 1),
    ],
    "test/press.test.tsx": [
        ("'fumadocs-core/",
         "'docs-core/", 2),
    ],
    "tsdown.config.ts": [
        ("'fumadocs-obsidian': './src/bin.ts'",
         "'docs-obsidian': './src/bin.ts'", 1),
    ],
}


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, value):
        for stream in self.streams:
            stream.write(value)
            stream.flush()

    def flush(self):
        for stream in self.streams:
            stream.flush()


def log(message=""):
    print(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory(directory: Path) -> set[str]:
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def transform(relative: str, original: bytes) -> bytes:
    rules = REPLACEMENTS.get(relative)
    if not rules:
        return original

    content = original.decode("utf-8")

    # 先检查所有规则的匹配次数，再执行替换。
    for old, new, expected_count in rules:
        actual_count = content.count(old)
        if actual_count != expected_count:
            raise RuntimeError(
                f"Unexpected reference count in {relative}: "
                f"{old!r}, expected={expected_count}, actual={actual_count}"
            )

    for old, new, expected_count in rules:
        content = content.replace(old, new)

    return content.encode("utf-8")


def main():
    log("Migration: fumadocs-obsidian -> docs-obsidian")
    log(f"Repository: {ROOT}")

    if not SOURCE.is_dir():
        raise RuntimeError(f"Upstream package not found: {SOURCE}")

    source_files = inventory(SOURCE)

    if source_files != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - source_files)
        unexpected = sorted(source_files - EXPECTED_FILES)
        raise RuntimeError(
            f"Upstream file inventory mismatch\n"
            f"Missing: {missing}\n"
            f"Unexpected: {unexpected}"
        )

    log(f"Upstream files: {len(source_files)}")
    log("[1/4] Checking upstream package")

    expected = {}
    original_hashes = {}

    for relative in sorted(source_files):
        original = (SOURCE / relative).read_bytes()
        original_hashes[relative] = sha256(original)
        expected[relative] = transform(relative, original)

    log("[2/4] Copying and migrating package")

    if TARGET.exists():
        log("Target already exists; verifying idempotency")

        if inventory(TARGET) != EXPECTED_FILES:
            raise RuntimeError(
                "Existing target inventory differs; refusing to overwrite."
            )

        for relative, expected_data in expected.items():
            actual = (TARGET / relative).read_bytes()
            if actual != expected_data:
                raise RuntimeError(
                    f"Existing target differs from expected result: {relative}"
                )
    else:
        shutil.copytree(SOURCE, TARGET)

        for relative, expected_data in expected.items():
            target_path = TARGET / relative
            if target_path.read_bytes() != expected_data:
                target_path.write_bytes(expected_data)

    log("[3/4] Verifying migration")

    if inventory(TARGET) != EXPECTED_FILES:
        raise RuntimeError("Target file inventory verification failed")

    package = (TARGET / "package.json").read_text(encoding="utf-8")

    for value in (
        '"name": "docs-obsidian"',
        '"docs-obsidian": "./dist/bin.js"',
        '"docs-local-content": "workspace:*"',
        '"docs-core":',
        '"docs-tsconfig": "workspace:*"',
    ):
        if value not in package:
            raise RuntimeError(f"Package metadata verification failed: {value}")

    tsconfig = (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    if '"docs-tsconfig/react-library.json"' not in tsconfig:
        raise RuntimeError("TypeScript configuration verification failed")

    # 所有未声明修改的文件必须与上游完全一致。
    for relative in sorted(EXPECTED_FILES - set(REPLACEMENTS)):
        actual_hash = sha256((TARGET / relative).read_bytes())
        if actual_hash != original_hashes[relative]:
            raise RuntimeError(f"Unexpected upstream file modification: {relative}")

    # 所有目标文件必须等于预先计算的迁移结果。
    for relative, expected_data in expected.items():
        if (TARGET / relative).read_bytes() != expected_data:
            raise RuntimeError(f"Migration output mismatch: {relative}")

    log("File inventory: PASS")
    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Core references: PASS")
    log("local-content references: PASS")
    log("CLI and build entry names: PASS")
    log("Tests and fixtures preserved: PASS")
    log("README and CHANGELOG preserved: PASS")
    log("Unmodified upstream files: PASS")

    log("[4/4] Updating root pnpm lockfile")

    subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        check=True,
    )

    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.is_file():
        raise RuntimeError("pnpm-lock.yaml not found")

    lock_content = lockfile.read_text(encoding="utf-8")
    if "packages/docs-obsidian:" not in lock_content:
        raise RuntimeError("Lockfile importer packages/docs-obsidian not found")

    log("Lockfile importer: PASS")
    log("Migration result: SUCCESS")
    log("Source: fumadocs-dev/packages/obsidian")
    log("Target: packages/docs-obsidian")


if __name__ == "__main__":
    with LOG.open("a", encoding="utf-8") as log_file:
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        tee = Tee(old_stdout, log_file)
        sys.stdout = tee
        sys.stderr = tee

        try:
            main()
        except Exception as exc:
            log("Migration result: FAILED")
            log(str(exc))
            raise
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr