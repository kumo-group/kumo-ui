#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/shared-api"
TARGET = ROOT / "packages/docs-shared-api"
LOG = ROOT / "1.txt"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "package.json",
    "registry/index.ts",
    "src/auto-anchor/index.tsx",
    "src/codegen.ts",
    "src/components/accordion.tsx",
    "src/components/badge.tsx",
    "src/components/collapsible.tsx",
    "src/components/copy-typescript.tsx",
    "src/components/defaults.tsx",
    "src/components/dialog.tsx",
    "src/components/example.tsx",
    "src/components/playground/fields.tsx",
    "src/components/playground/json-editor.tsx",
    "src/components/playground/log.tsx",
    "src/components/playground/panels.tsx",
    "src/components/playground/param-input.tsx",
    "src/components/playground/result.tsx",
    "src/components/playground/schema.tsx",
    "src/components/playground/server-select.tsx",
    "src/components/schema/client.tsx",
    "src/components/schema/index.tsx",
    "src/components/segmented.tsx",
    "src/components/select-tab.tsx",
    "src/components/select.tsx",
    "src/components/spinner.tsx",
    "src/i18n.ts",
    "src/source.ts",
    "src/utils/cn.ts",
    "src/utils/code-block.ts",
    "src/utils/document-cache.ts",
    "src/utils/id-to-title.ts",
    "src/utils/is-plain-object.ts",
    "src/utils/url.ts",
    "src/utils/use-query.ts",
    "src/utils/use-server-store.ts",
    "test/codegen.test.ts",
    "test/fixtures/double-oneof.yaml",
    "test/playground.test.tsx",
    "test/schema.test.tsx",
    "test/source.test.ts",
    "test/utils.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
}

# 每条规则：(原文, 替换文本, 预期次数)
RULES = {
    "package.json": [
        ('"name": "shared-api"', '"name": "docs-shared-api"', 1),
        (
            '"@fumadocs/json-schema": "workspace:*"',
            '"docs-json-schema": "workspace:*"',
            1,
        ),
        (
            '"@fumari/stf": "workspace:*"',
            '"docs-stf": "workspace:*"',
            1,
        ),
        ('"fumadocs-core":', '"docs-core":', 2),
        ('"fumadocs-ui":', '"docs-ui":', 2),
        (
            '"tsconfig": "workspace:*"',
            '"docs-tsconfig": "workspace:*"',
            1,
        ),
    ],

    "tsconfig.json": [
        (
            '"tsconfig/react-library.json"',
            '"docs-tsconfig/react-library.json"',
            1,
        ),
    ],

    "registry/index.ts": [
        ("'fumadocs-core'", "'docs-core'", 1),
        ("'fumadocs-ui'", "'docs-ui'", 1),
        ("'@fumadocs/json-schema'", "'docs-json-schema'", 1),
        ("'@fumari/stf'", "'docs-stf'", 1),
    ],

    "tsdown.config.ts": [
        (
            "'../shared/compile-package-translations.ts'",
            "'../../fumadocs-dev/packages/shared/compile-package-translations.ts'",
            1,
        ),
        (
            "'../json-schema/src/react.ts'",
            "'../docs-json-schema/src/react.ts'",
            1,
        ),
    ],

    "src/components/playground/fields.tsx": [
        ("'@fumari/stf'", "'docs-stf'", 1),
        ("'@fumari/stf/lib/utils'", "'docs-stf/lib/utils'", 1),
        ("'@fumadocs/json-schema'", "'docs-json-schema'", 1),
        ("'fumadocs-ui/", "'docs-ui/", 2),
    ],

    "src/components/playground/json-editor.tsx": [
        ("'@fumari/stf'", "'docs-stf'", 1),
    ],

    "src/components/playground/panels.tsx": [
        ("'@fumari/stf'", "'docs-stf'", 1),
        ("'@fumari/stf/lib/utils'", "'docs-stf/lib/utils'", 1),
        ("'fumadocs-ui/", "'docs-ui/", 2),
    ],

    "src/components/playground/param-input.tsx": [
        ("'@fumari/stf'", "'docs-stf'", 1),
        ("'@fumadocs/json-schema'", "'docs-json-schema'", 1),
    ],

    "src/components/playground/schema.tsx": [
        ("'@fumadocs/json-schema'", "'docs-json-schema'", 1),
        ("'@fumari/stf'", "'docs-stf'", 1),
        ("'@fumari/stf/lib/utils'", "'docs-stf/lib/utils'", 1),
    ],

    "src/components/playground/server-select.tsx": [
        ("'@fumari/stf'", "'docs-stf'", 1),
    ],

    "src/components/schema/client.tsx": [
        ("'fumadocs-ui/", "'docs-ui/", 2),
        ("'@fumadocs/json-schema/", "'docs-json-schema/", 2),
    ],

    "src/components/schema/index.tsx": [
        ("'@fumadocs/json-schema/", "'docs-json-schema/", 1),
    ],

    "src/i18n.ts": [
        ("'fumadocs-core/", "'docs-core/", 1),
    ],

    "src/source.ts": [
        ("'fumadocs-core/", "'docs-core/", 1),
    ],

    "test/playground.test.tsx": [
        ("'@fumari/stf'", "'docs-stf'", 1),
    ],

    "test/schema.test.tsx": [
        ("'@fumadocs/json-schema/", "'docs-json-schema/", 1),
        ("'fumadocs-core/", "'docs-core/", 1),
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
        path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file()
    }


def transform(relative: str, original: bytes) -> bytes:
    rules = RULES.get(relative, [])
    content = original.decode("utf-8")

    # 所有规则先检查，再执行替换。
    # 避免某条规则失败时产生部分修改。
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


def verify_package():
    package = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )

    if package.get("name") != "docs-shared-api":
        raise RuntimeError("Package identity verification failed")

    dependencies = package.get("dependencies", {})
    dev_dependencies = package.get("devDependencies", {})
    peer_dependencies = package.get("peerDependencies", {})

    for name in ("docs-json-schema", "docs-stf"):
        if dependencies.get(name) != "workspace:*":
            raise RuntimeError(
                f"Missing workspace dependency: {name}"
            )

    for name in ("docs-core", "docs-ui", "docs-tsconfig"):
        if dev_dependencies.get(name) != "workspace:*":
            raise RuntimeError(
                f"Missing workspace devDependency: {name}"
            )

    for name in ("docs-core", "docs-ui"):
        if name not in peer_dependencies:
            raise RuntimeError(
                f"Missing peer dependency: {name}"
            )

    tsconfig = (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    if '"docs-tsconfig/react-library.json"' not in tsconfig:
        raise RuntimeError("TypeScript configuration verification failed")


def verify_build_paths():
    config = (TARGET / "tsdown.config.ts").read_text(encoding="utf-8")

    expected_paths = (
        "../../fumadocs-dev/packages/shared/compile-package-translations.ts",
        "../docs-json-schema/src/react.ts",
    )

    for path in expected_paths:
        if path not in config:
            raise RuntimeError(
                f"Build configuration path missing: {path}"
            )

    shared_helper = (
        ROOT
        / "fumadocs-dev/packages/shared/compile-package-translations.ts"
    )
    json_schema_source = (
        ROOT / "packages/docs-json-schema/src/react.ts"
    )

    if not shared_helper.is_file():
        raise RuntimeError(
            f"Shared build helper not found: {shared_helper}"
        )

    if not json_schema_source.is_file():
        raise RuntimeError(
            f"JSON Schema source not found: {json_schema_source}"
        )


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

    if result.returncode != 0:
        raise RuntimeError(
            f"pnpm install failed with exit code {result.returncode}"
        )

    lockfile = ROOT / "pnpm-lock.yaml"

    if not lockfile.is_file():
        raise RuntimeError("pnpm-lock.yaml not found")

    content = lockfile.read_text(encoding="utf-8")

    if "packages/docs-shared-api:" not in content:
        raise RuntimeError(
            "Lockfile importer packages/docs-shared-api not found"
        )

    log("Lockfile importer: PASS")


def main():
    log("Migration: shared-api -> docs-shared-api")
    log(f"Repository: {ROOT}")

    if not SOURCE.is_dir():
        raise RuntimeError(f"Upstream package not found: {SOURCE}")

    log("[1/4] Checking upstream package")

    source_files = inventory(SOURCE)

    if source_files != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - source_files)
        unexpected = sorted(source_files - EXPECTED_FILES)

        raise RuntimeError(
            "Upstream file inventory mismatch\n"
            f"Missing: {missing}\n"
            f"Unexpected: {unexpected}"
        )

    log(f"Upstream files: {len(source_files)}")

    expected_contents = {}
    source_hashes = {}

    for relative in sorted(source_files):
        original = (SOURCE / relative).read_bytes()

        source_hashes[relative] = digest(original)
        expected_contents[relative] = transform(relative, original)

    log("[2/4] Copying and migrating package")

    if TARGET.exists():
        log("Target already exists; checking idempotency")

        if inventory(TARGET) != EXPECTED_FILES:
            raise RuntimeError(
                "Existing target inventory differs; refusing to overwrite"
            )

        for relative, expected in expected_contents.items():
            actual = (TARGET / relative).read_bytes()

            if actual != expected:
                raise RuntimeError(
                    f"Existing target differs from expected result: {relative}"
                )
    else:
        shutil.copytree(SOURCE, TARGET)

        for relative, expected in expected_contents.items():
            target_file = TARGET / relative

            if target_file.read_bytes() != expected:
                target_file.write_bytes(expected)

    log("[3/4] Verifying migration")

    if inventory(TARGET) != EXPECTED_FILES:
        raise RuntimeError("Target file inventory verification failed")

    verify_package()
    verify_build_paths()

    # 验证每个迁移文件都与预期结果完全一致。
    for relative, expected in expected_contents.items():
        if (TARGET / relative).read_bytes() != expected:
            raise RuntimeError(
                f"Migration output mismatch: {relative}"
            )

    # 未列入规则的文件必须与上游保持完全一致。
    unchanged = EXPECTED_FILES - set(RULES)

    for relative in sorted(unchanged):
        actual = digest((TARGET / relative).read_bytes())

        if actual != source_hashes[relative]:
            raise RuntimeError(
                f"Unexpected upstream file modification: {relative}"
            )

    log("File inventory: PASS")
    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Core references: PASS")
    log("UI references: PASS")
    log("JSON Schema references: PASS")
    log("STF references: PASS")
    log("Registry dependencies: PASS")
    log("Test references: PASS")
    log("Shared build helper path: PASS")
    log("JSON Schema build path: PASS")
    log("Build configuration preserved: PASS")
    log("Unmodified upstream files: PASS")

    update_lockfile()

    log("Migration result: SUCCESS")
    log("Source: fumadocs-dev/packages/shared-api")
    log("Target: packages/docs-shared-api")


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