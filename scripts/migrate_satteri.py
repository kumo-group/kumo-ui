
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/satteri"
TARGET = ROOT / "packages/docs-satteri"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/satteri"
NEW_NAME = "docs-satteri"

EXPECTED_FILES = {
    "CHANGELOG.md",
    "package.json",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
    "src/compile.ts",
    "src/index.ts",
    "src/local-md/client.ts",
    "src/local-md/compiler.ts",
    "src/local-md/dev/react-client.ts",
    "src/local-md/dev/vite.ts",
    "src/local-md/dev/ws.ts",
    "src/local-md/index.ts",
    "src/local-md/renderer.ts",
    "src/preset.ts",
    "src/rehype-code.ts",
    "src/rehype-katex.ts",
    "src/rehype-table.ts",
    "src/rehype-toc.ts",
    "src/remark-auto-type-table.ts",
    "src/remark-block-id.ts",
    "src/remark-code-tab.ts",
    "src/remark-directive-admonition.ts",
    "src/remark-heading.ts",
    "src/remark-image.ts",
    "src/remark-include.ts",
    "src/remark-llms.ts",
    "src/remark-mdx-files.ts",
    "src/remark-mdx-mermaid.ts",
    "src/remark-npm.ts",
    "src/remark-show.ts",
    "src/remark-steps.ts",
    "src/remark-structure.ts",
    "src/remark-ts2js.ts",
    "src/stringifier.ts",
    "src/utils.ts",
    "test/compile.test.ts",
    "test/format.test.ts",
    "test/local-md.test.ts",
    "test/preset.test.ts",
    "test/rehype-toc.test.ts",
    "test/remark-auto-type-table.test.ts",
    "test/remark-code-tab.test.ts",
    "test/remark-directive-admonition.test.ts",
    "test/remark-heading.test.ts",
    "test/remark-include.test.ts",
    "test/remark-llms.test.ts",
    "test/remark-mdx-files.test.ts",
    "test/remark-misc.test.ts",
    "test/remark-npm.test.ts",
    "test/remark-show.test.ts",
    "test/remark-steps.test.ts",
    "test/remark-structure.test.ts",
    "test/remark-ts2js.test.ts",
    "test/fixtures/img.png",
    "test/fixtures/local-md/content/guide.md",
    "test/fixtures/local-md/content/index.mdx",
    "test/fixtures/local-md/content/meta.json",
    "test/fixtures/local-md/expressions.compiler.json",
    "test/fixtures/local-md/expressions.mdx",
    "test/fixtures/local-md/expressions.renderer.json",
    "test/fixtures/local-md/jsx.compiler.json",
    "test/fixtures/local-md/jsx.mdx",
    "test/fixtures/local-md/jsx.renderer.json",
    "test/fixtures/local-md/rich.compiler.json",
    "test/fixtures/local-md/rich.md",
    "test/fixtures/local-md/rich.renderer.json",
    "test/fixtures/local-md/simple.compiler.json",
    "test/fixtures/local-md/simple.md",
    "test/fixtures/local-md/simple.renderer.json",
    "test/fixtures/remark-include/code.ts",
    "test/fixtures/remark-include/content.mdx",
    "test/fixtures/remark-include/cycle-a.mdx",
    "test/fixtures/remark-include/cycle-b.mdx",
    "test/fixtures/remark-include/image.md",
    "test/fixtures/remark-include/nested/deep.md",
    "test/fixtures/remark-include/nested/inner.mdx",
    "test/fixtures/remark-include/sections.mdx",
    "test/fixtures/remark-include/with-code.mdx",
    "test/fixtures/remark-llms-jsx.output.js",
    "test/fixtures/type-table.ts",
}

# 仅修改包自身的 package.json 中的依赖名称。
DEPENDENCY_RENAMES = {
    "@fumadocs/local-content": "docs-local-content",
    "@fumari/image-size": "docs-image-size",
    "@fumari/oxc-wasm": "docs-oxc-wasm",
    "fumadocs-core": "docs-core",
    "fumadocs-typescript": "docs-typescript",
    "tsconfig": "docs-tsconfig",
}

# 源码和测试中的内部包引用。
SOURCE_RENAMES = {
    "@fumadocs/local-content": "docs-local-content",
    "@fumari/image-size": "docs-image-size",
    "@fumari/oxc-wasm": "docs-oxc-wasm",
    "fumadocs-core": "docs-core",
    "fumadocs-typescript": "docs-typescript",
}


def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def fail(message: str) -> None:
    raise RuntimeError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path: Path) -> set[str]:
    return {
        p.relative_to(path).as_posix()
        for p in path.rglob("*")
        if p.is_file()
    }


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def expected_manifest(source_data: dict) -> dict:
    data = json.loads(json.dumps(source_data))

    if data.get("name") != OLD_NAME:
        fail(
            f"Unexpected package name: {data.get('name')!r}, "
            f"expected {OLD_NAME!r}"
        )

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = data.get(section, {})
        for old, new in DEPENDENCY_RENAMES.items():
            if old in dependencies:
                if new in dependencies:
                    fail(
                        f"Duplicate dependency mapping in {section}: "
                        f"{old} and {new}"
                    )
                dependencies[new] = dependencies.pop(old)

    data["name"] = NEW_NAME
    return data


def expected_tsconfig(source_data: dict) -> dict:
    data = json.loads(json.dumps(source_data))

    if data.get("extends") != "tsconfig/base.json":
        fail(
            "Unexpected tsconfig extends: "
            f"{data.get('extends')!r}"
        )

    data["extends"] = "docs-tsconfig/base.json"
    return data


def expected_source_text(relative: str, source_text: str) -> str:
    result = source_text

    if relative == "tsconfig.json":
        return json.dumps(
            expected_tsconfig(json.loads(source_text)),
            ensure_ascii=False,
            indent=2,
        ) + "\n"

    for old, new in SOURCE_RENAMES.items():
        result = result.replace(old, new)

    return result


def prepare_source() -> None:
    if not SOURCE.is_dir():
        fail(f"Upstream package not found: {SOURCE}")

    actual = inventory(SOURCE)

    if actual != EXPECTED_FILES:
        missing = sorted(EXPECTED_FILES - actual)
        unexpected = sorted(actual - EXPECTED_FILES)
        fail(
            "Upstream file inventory mismatch\n"
            f"Missing: {missing}\n"
            f"Unexpected: {unexpected}"
        )

    log(f"Upstream file inventory: PASS ({len(actual)} files)")

    source_manifest = read_json(SOURCE / "package.json")
    expected_manifest(source_manifest)
    log("Package metadata precheck: PASS")

    expected_tsconfig(read_json(SOURCE / "tsconfig.json"))
    log("TypeScript configuration precheck: PASS")

    # 预先统计源码和测试中的内部包引用。
    counts = {name: 0 for name in SOURCE_RENAMES}

    for relative in EXPECTED_FILES:
        if not (
            relative.startswith("src/")
            or relative.startswith("test/")
            or relative in {
                "tsdown.config.ts",
                "vitest.config.ts",
            }
        ):
            continue

        path = SOURCE / relative
        if path.suffix not in {".ts", ".tsx", ".js", ".jsx", ".mjs"}:
            continue

        content = path.read_text(encoding="utf-8")
        for name in counts:
            counts[name] += content.count(name)

    for name, count in counts.items():
        log(f"Source reference count: {name} = {count}")

    log("Source reference precheck: PASS")


def prepare_target() -> None:
    if TARGET.exists():
        if not TARGET.is_dir():
            fail(f"Target exists but is not a directory: {TARGET}")

        actual = inventory(TARGET)
        if actual != EXPECTED_FILES:
            missing = sorted(EXPECTED_FILES - actual)
            unexpected = sorted(actual - EXPECTED_FILES)
            fail(
                "Existing target inventory mismatch; refusing overwrite\n"
                f"Missing: {missing}\n"
                f"Unexpected: {unexpected}"
            )

        log("Existing target inventory: PASS")
        return

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE, TARGET)
    log(f"Copied complete package to {TARGET}")


def apply_json() -> None:
    source_path = SOURCE / "package.json"
    target_path = TARGET / "package.json"

    source_data = read_json(source_path)
    expected_data = expected_manifest(source_data)
    current_data = read_json(target_path)

    if current_data == expected_data:
        log("Already migrated: package.json")
        return

    if current_data != source_data:
        fail(
            "package.json differs from both upstream "
            "and expected migration result"
        )

    write_json(target_path, expected_data)
    log("Migrated: package.json")


def apply_text(relative: str) -> None:
    source_path = SOURCE / relative
    target_path = TARGET / relative

    source_text = source_path.read_text(encoding="utf-8")
    expected_text = expected_source_text(relative, source_text)
    current_text = target_path.read_text(encoding="utf-8")

    if current_text == expected_text:
        return

    if current_text != source_text:
        fail(
            f"{relative} differs from both upstream "
            "and expected migration result"
        )

    target_path.write_text(expected_text, encoding="utf-8")


def apply_sources() -> None:
    changed = []

    for relative in sorted(EXPECTED_FILES):
        if relative == "package.json":
            continue

        if relative == "tsconfig.json":
            source_data = read_json(SOURCE / relative)
            expected_data = expected_tsconfig(source_data)
            target_data = read_json(TARGET / relative)

            if target_data == expected_data:
                continue
            if target_data != source_data:
                fail("tsconfig.json differs from upstream and expected result")

            write_json(TARGET / relative, expected_data)
            changed.append(relative)
            continue

        if not (
            relative.startswith("src/")
            or relative.startswith("test/")
            or relative in {
                "tsdown.config.ts",
                "vitest.config.ts",
            }
        ):
            continue

        if Path(relative).suffix not in {
            ".ts", ".tsx", ".js", ".jsx", ".mjs"
        }:
            continue

        source_text = (SOURCE / relative).read_text(encoding="utf-8")
        expected_text = expected_source_text(relative, source_text)
        current_text = (TARGET / relative).read_text(encoding="utf-8")

        if current_text == expected_text:
            continue

        if current_text != source_text:
            fail(
                f"{relative} differs from both upstream "
                "and expected migration result"
            )

        (TARGET / relative).write_text(
            expected_text,
            encoding="utf-8",
        )
        changed.append(relative)

    for relative in changed:
        log(f"Migrated: {relative}")

    log(f"Source/config migration: PASS ({len(changed)} files changed)")


def verify() -> None:
    if inventory(TARGET) != EXPECTED_FILES:
        fail("File inventory verification failed")

    log(f"File inventory: PASS ({len(EXPECTED_FILES)} files)")

    expected_data = expected_manifest(read_json(SOURCE / "package.json"))
    actual_data = read_json(TARGET / "package.json")

    if actual_data != expected_data:
        fail("Package metadata verification failed")

    log("Package identity and workspace dependencies: PASS")

    expected_config = expected_tsconfig(
        read_json(SOURCE / "tsconfig.json")
    )
    actual_config = read_json(TARGET / "tsconfig.json")

    if actual_config != expected_config:
        fail("TypeScript configuration verification failed")

    log("TypeScript configuration: PASS")

    for relative in EXPECTED_FILES:
        if relative == "package.json":
            continue

        source_path = SOURCE / relative
        target_path = TARGET / relative

        if (
            relative.startswith("src/")
            or relative.startswith("test/")
            or relative in {"tsdown.config.ts", "vitest.config.ts"}
        ) and source_path.suffix in {
            ".ts", ".tsx", ".js", ".jsx", ".mjs"
        }:
            expected_text = expected_source_text(
                relative,
                source_path.read_text(encoding="utf-8"),
            )
            actual_text = target_path.read_text(encoding="utf-8")

            if actual_text != expected_text:
                fail(f"Source reference verification failed: {relative}")

        elif relative == "tsconfig.json":
            continue
        elif digest(source_path) != digest(target_path):
            fail(f"Unmodified upstream file changed: {relative}")

    log("Source package references: PASS")
    log("Tests and fixtures preserved: PASS")
    log("Unmodified upstream files: PASS")


def run(command: list[str]) -> None:
    log("$ " + " ".join(command))

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    output = result.stdout or ""
    if output:
        for line in output.rstrip().splitlines():
            log(line)

    if result.returncode != 0:
        fail(
            f"Command failed with exit code {result.returncode}: "
            f"{' '.join(command)}"
        )


def verify_lockfile() -> None:
    lockfile = ROOT / "pnpm-lock.yaml"

    if not lockfile.is_file():
        fail("pnpm-lock.yaml not found")

    content = lockfile.read_text(encoding="utf-8")

    if "  packages/docs-satteri:" not in content:
        fail("Lockfile importer not found: packages/docs-satteri")

    log("Lockfile importer: PASS")


def main() -> None:
    log("=" * 72)
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    log("[1/4] Checking upstream package")
    prepare_source()

    log("[2/4] Copying and migrating package")
    prepare_target()
    apply_json()
    apply_sources()

    log("[3/4] Verifying migration")
    verify()

    log("[4/4] Updating root pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])
    verify_lockfile()

    log("=" * 72)
    log(f"SUCCESS: {OLD_NAME} -> {NEW_NAME}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 72)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
