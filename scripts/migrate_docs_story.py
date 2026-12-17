#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/story"
TARGET = ROOT / "packages/docs-story"
LOG = ROOT / "1.txt"

EXPECTED_FILES = {
    ".oxlintrc.json", "CHANGELOG.md", "css/preset.css",
    "package.json", "registry/index.ts",
    "src/cache/fs.ts", "src/cache/index.ts",
    "src/client/compiled.tsx", "src/client/components/select.tsx",
    "src/client/controls.tsx", "src/client/fields.tsx",
    "src/client/frame.tsx", "src/client/with-control.tsx",
    "src/i18n.ts", "src/index.browser.ts", "src/index.tsx",
    "src/next/client.tsx", "src/next/index.ts", "src/provider.tsx",
    "src/type-tree/builder.ts", "src/type-tree/collapse.ts",
    "src/type-tree/index.browser.ts", "src/type-tree/index.ts",
    "src/type-tree/sampler.ts", "src/type-tree/stringify.ts",
    "src/type-tree/types.ts", "src/type-tree/validator.ts",
    "src/utils/args.ts", "src/utils/cn.ts", "src/utils/generate.ts",
    "src/utils/parse.ts", "src/utils/project.ts",
    "src/utils/serialization.ts", "src/utils/transform.ts",
    "src/vite/client.tsx", "src/vite/index.ts",
    "src/webpack/story.ts", "tsconfig.json", "tsdown.config.ts",
}

# (原文, 新文本, 预期次数)
RULES = {
    "package.json": [
        ('"name": "@fumadocs/story"', '"name": "docs-story"', 1),
        ('"@fumari/stf": "workspace:*"', '"docs-stf": "workspace:*"', 1),
        ('"fumadocs-core":', '"docs-core":', 2),
        ('"fumadocs-ui":', '"docs-ui":', 2),
        ('"tsconfig": "workspace:*"', '"docs-tsconfig": "workspace:*"', 1),
    ],
    "tsconfig.json": [
        ('"tsconfig/react-library.json"',
         '"docs-tsconfig/react-library.json"', 1),
    ],
    "src/i18n.ts": [
        ("'fumadocs-core/", "'docs-core/", 1),
    ],
    "src/client/controls.tsx": [
        ("'@fumari/stf", "'docs-stf", 2),
        ("'fumadocs-ui/", "'docs-ui/", 1),
    ],
    "src/client/fields.tsx": [
        ("'@fumari/stf", "'docs-stf", 2),
    ],
    "src/provider.tsx": [
        ("'@fumari/stf", "'docs-stf", 1),
    ],
    "src/utils/args.ts": [
        ("'@fumari/stf", "'docs-stf", 1),
    ],
    "src/index.tsx": [
        ("@fumadocs/story", "docs-story", 1),
    ],
    "src/client/compiled.tsx": [
        ("@fumadocs/story", "docs-story", 3),
    ],
    "src/utils/generate.ts": [
        ("@fumadocs/story", "docs-story", 2),
    ],
    "src/utils/transform.ts": [
        ("@fumadocs/story", "docs-story", 1),
    ],
    "src/next/index.ts": [
        ("@fumadocs/story", "docs-story", 2),
    ],
    "src/vite/index.ts": [
        ("@fumadocs/story", "docs-story", 1),
    ],
    "src/webpack/story.ts": [
        ("@fumadocs/story", "docs-story", 1),
    ],
    "registry/index.ts": [
        ("'fumadocs-core'", "'docs-core'", 1),
        ("'fumadocs-ui'", "'docs-ui'", 1),
        ("'@fumadocs/story'", "'docs-story'", 1),
        ("'@fumari/stf'", "'docs-stf'", 1),
        (
            "dev dependency of `@fumadocs/story`",
            "dev dependency of `docs-story`",
            1,
        ),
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


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory(directory: Path) -> set[str]:
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def transform(relative: str, original: bytes) -> bytes:
    rules = RULES.get(relative, [])
    content = original.decode("utf-8")

    # 先检查全部匹配次数，再进行任何替换。
    for old, new, expected in rules:
        actual = content.count(old)
        if actual != expected:
            raise RuntimeError(
                f"Unexpected reference count in {relative}: "
                f"{old!r}, expected={expected}, actual={actual}"
            )

    for old, new, expected in rules:
        content = content.replace(old, new)

    return content.encode("utf-8")


def verify_package(expected):
    package = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )

    if package.get("name") != "docs-story":
        raise RuntimeError("Package name verification failed")

    dependencies = package.get("dependencies", {})
    dev_dependencies = package.get("devDependencies", {})
    peer_dependencies = package.get("peerDependencies", {})

    for name, section in (
        ("docs-stf", dependencies),
        ("docs-core", dev_dependencies),
        ("docs-ui", dev_dependencies),
        ("docs-tsconfig", dev_dependencies),
    ):
        if name not in section:
            raise RuntimeError(f"Missing dependency: {name}")

    for name in ("docs-core", "docs-ui"):
        if name not in peer_dependencies:
            raise RuntimeError(f"Missing peer dependency: {name}")

    tsconfig = (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    if '"docs-tsconfig/react-library.json"' not in tsconfig:
        raise RuntimeError("TypeScript configuration verification failed")

    for relative, expected_data in expected.items():
        if (TARGET / relative).read_bytes() != expected_data:
            raise RuntimeError(f"Migration output mismatch: {relative}")


def update_lockfile():
    log("[4/4] Updating root pnpm lockfile")
    log("$ pnpm install --lockfile-only")

    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    if result.stdout:
        log(result.stdout.rstrip())

    if result.returncode:
        raise RuntimeError(
            f"pnpm install failed with exit code {result.returncode}"
        )

    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.is_file():
        raise RuntimeError("pnpm-lock.yaml not found")

    content = lockfile.read_text(encoding="utf-8")
    if "packages/docs-story:" not in content:
        raise RuntimeError("Lockfile importer packages/docs-story not found")

    log("Lockfile importer: PASS")


def main():
    log("Migration: @fumadocs/story -> docs-story")
    log(f"Repository: {ROOT}")

    if not SOURCE.is_dir():
        raise RuntimeError(f"Upstream package not found: {SOURCE}")

    log("[1/4] Checking upstream package")
    source_files = inventory(SOURCE)

    if source_files != EXPECTED_FILES:
        raise RuntimeError(
            "Upstream file inventory mismatch\n"
            f"Missing: {sorted(EXPECTED_FILES - source_files)}\n"
            f"Unexpected: {sorted(source_files - EXPECTED_FILES)}"
        )

    log(f"Upstream files: {len(source_files)}")

    expected = {}
    source_hashes = {}

    for relative in sorted(source_files):
        original = (SOURCE / relative).read_bytes()
        source_hashes[relative] = digest(original)
        expected[relative] = transform(relative, original)

    log("[2/4] Copying and migrating package")

    if TARGET.exists():
        log("Target already exists; checking idempotency")

        if inventory(TARGET) != EXPECTED_FILES:
            raise RuntimeError(
                "Existing target inventory differs; refusing to overwrite"
            )

        for relative, expected_data in expected.items():
            if (TARGET / relative).read_bytes() != expected_data:
                raise RuntimeError(
                    f"Existing target differs: {relative}"
                )
    else:
        shutil.copytree(SOURCE, TARGET)

        for relative, expected_data in expected.items():
            target_file = TARGET / relative
            if target_file.read_bytes() != expected_data:
                target_file.write_bytes(expected_data)

    log("[3/4] Verifying migration")

    if inventory(TARGET) != EXPECTED_FILES:
        raise RuntimeError("Target file inventory verification failed")

    verify_package(expected)

    unchanged = EXPECTED_FILES - set(RULES)
    for relative in sorted(unchanged):
        actual = digest((TARGET / relative).read_bytes())
        if actual != source_hashes[relative]:
            raise RuntimeError(
                f"Unexpected upstream file modification: {relative}"
            )

    if (
        (TARGET / "CHANGELOG.md").read_bytes()
        != (SOURCE / "CHANGELOG.md").read_bytes()
    ):
        raise RuntimeError("CHANGELOG.md was modified")

    for message in (
        "File inventory: PASS",
        "Package identity: PASS",
        "Workspace dependencies: PASS",
        "Peer dependencies: PASS",
        "TypeScript configuration: PASS",
        "Core references: PASS",
        "UI references: PASS",
        "STF references: PASS",
        "Runtime self-references: PASS",
        "Registry package names: PASS",
        "Build configuration preserved: PASS",
        "CHANGELOG preserved: PASS",
        "Unmodified upstream files: PASS",
    ):
        log(message)

    update_lockfile()

    log("Migration result: SUCCESS")
    log("Source: fumadocs-dev/packages/story")
    log("Target: packages/docs-story")


if __name__ == "__main__":
    with LOG.open("a", encoding="utf-8") as log_file:
        old_stdout, old_stderr = sys.stdout, sys.stderr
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