
#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "fumadocs-dev/packages/mdx"
TARGET = ROOT / "packages/docs-mdx"
LOG = ROOT / "1.txt"

PACKAGE_MAP = {
    "fumadocs-mdx": "docs-mdx",
    "@fumari/oxc-wasm": "docs-oxc-wasm",
    "@fumadocs/satteri": "docs-satteri",
    "@fumadocs/vite": "docs-vite",
    "fumadocs-core": "docs-core",
    "tsconfig": "docs-tsconfig",
}

EXPECTED_FILES = """
.oxlintrc.json
CHANGELOG.md
package.json
src/bun/evaluate.ts
src/bun/index.ts
src/config/define.ts
src/config/index.ts
src/config/load-from-file.ts
src/config/preset.ts
src/core.ts
src/index.ts
src/loaders/adapter.ts
src/loaders/config.ts
src/loaders/index.ts
src/loaders/mdx/build-default.ts
src/loaders/mdx/build-satteri.ts
src/loaders/mdx/build.ts
src/loaders/mdx/code.ts
src/loaders/mdx/index.ts
src/loaders/mdx/last-modified.ts
src/loaders/mdx/mdast-utils.ts
src/loaders/mdx/remark-postprocess.ts
src/loaders/meta.ts
src/macro/eval.ts
src/macro/index.ts
src/macro/options.ts
src/macro/transform.ts
src/next/evaluate.ts
src/next/index.ts
src/node/_loader.ts
src/node/index.ts
src/press.ts
src/rolldown/evaluate.ts
src/rolldown/index.ts
src/runtime/macro.browser.ts
src/runtime/macro.ts
src/utils/codegen.ts
src/utils/env.ts
src/utils/page.ts
src/vite/index.ts
src/webpack/index.ts
src/webpack/macro.ts
src/webpack/mdx.ts
src/webpack/meta.ts
test/fixtures/generate-index-docs/folder/test.mdx
test/fixtures/generate-index-docs/index.mdx
test/fixtures/generate-index-docs/meta.json
test/fixtures/generate-index/folder/test.mdx
test/fixtures/generate-index/index.mdx
test/fixtures/generate-index/meta.json
test/fixtures/macro-browser.output.ts
test/fixtures/macro-import.output.ts
test/fixtures/macro-vite.output.ts
test/fixtures/macro/consumer.ts
test/fixtures/macro/source.ts
test/fixtures/macro/vite.ts
test/fixtures/remark-include/braces.md
test/fixtures/remark-include/code.ts
test/fixtures/remark-include/esm.mdx
test/fixtures/remark-include/index.mdx
test/fixtures/remark-include/test.mdx
test/load-config.test.ts
test/macro.test.ts
test/next.test.ts
test/page-code.test.ts
test/press.test.ts
test/remark-include.test.ts
test/remark-postprocess.test.ts
test/runtime.test.ts
test/satteri-toc-count.test.ts
test/satteri.test.ts
tsconfig.json
tsdown.config.ts
vitest.config.ts
""".strip().splitlines()

EXPECTED_SET = set(EXPECTED_FILES)

TEXT_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".json", ".mdx", ".md", ".yaml", ".yml",
}


def log(message: str) -> None:
    line = f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {message}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def fail(message: str) -> None:
    log(f"ERROR: {message}")
    raise RuntimeError(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(directory: Path) -> set[str]:
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def show_difference(actual: set[str], expected: set[str]) -> None:
    for item in sorted(expected - actual):
        log(f"Missing file: {item}")
    for item in sorted(actual - expected):
        log(f"Unexpected file: {item}")


def replace_package_specifiers(content: str) -> tuple[str, dict[str, int]]:
    counts: dict[str, int] = {}
    result = content

    for old, new in PACKAGE_MAP.items():
        pattern = re.compile(
            rf"(?<![A-Za-z0-9_@./-]){re.escape(old)}(?=(?:/|['\"`]))"
        )
        result, count = pattern.subn(new, result)
        if count:
            counts[old] = count

    return result, counts


def migrate_manifest(
    source_text: str,
    migrate_peer_meta: bool = True,
) -> str:
    data = json.loads(source_text)

    if data.get("name") != "fumadocs-mdx":
        fail(f"Unexpected upstream package name: {data.get('name')!r}")

    data["name"] = "docs-mdx"

    dependency_sections = (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    )

    for section in dependency_sections:
        dependencies = data.get(section)
        if not isinstance(dependencies, dict):
            continue

        for old, new in PACKAGE_MAP.items():
            if old not in dependencies:
                continue
            if new in dependencies:
                fail(f"Both old and new names exist in {section}: {old}, {new}")
            dependencies[new] = dependencies.pop(old)

    if migrate_peer_meta:
        metadata = data.get("peerDependenciesMeta")
        if isinstance(metadata, dict):
            for old, new in PACKAGE_MAP.items():
                if old not in metadata:
                    continue
                if new in metadata:
                    fail(
                        "Both old and new names exist in peerDependenciesMeta: "
                        f"{old}, {new}"
                    )
                metadata[new] = metadata.pop(old)

    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def migrate_tsconfig(source_text: str) -> str:
    data = json.loads(source_text)

    if data.get("extends") != "tsconfig/base.json":
        fail(f"Unexpected tsconfig extends: {data.get('extends')!r}")

    data["extends"] = "docs-tsconfig/base.json"

    compiler_options = data.get("compilerOptions", {})
    paths = compiler_options.get("paths", {})

    if paths.get("fumadocs-mdx/macro") != ["./src/macro/index.ts"]:
        fail("Unexpected fumadocs-mdx/macro path mapping")

    if paths.get("@fumadocs/satteri/*") != ["../satteri/dist/*"]:
        fail("Unexpected @fumadocs/satteri/* path mapping")

    paths["docs-mdx/macro"] = paths.pop("fumadocs-mdx/macro")
    paths.pop("@fumadocs/satteri/*")
    paths["docs-satteri/*"] = ["../docs-satteri/dist/*"]

    compiler_options["paths"] = paths

    types = compiler_options.get("types", [])
    compiler_options["types"] = [
        "docs-satteri" if item == "@fumadocs/satteri" else item
        for item in types
    ]

    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def prepare_expected_contents() -> tuple[dict[str, bytes], dict[str, str]]:
    expected: dict[str, bytes] = {}
    changed: dict[str, str] = {}

    for relative in sorted(EXPECTED_SET):
        source_path = SOURCE / relative
        if not source_path.is_file():
            fail(f"Missing upstream file: {relative}")

        raw = source_path.read_bytes()

        if relative == "package.json":
            expected[relative] = migrate_manifest(
                raw.decode("utf-8"), migrate_peer_meta=True
            ).encode("utf-8")
            changed[relative] = (
                "package name, workspace dependencies and peerDependenciesMeta"
            )
            continue

        if relative == "tsconfig.json":
            expected[relative] = migrate_tsconfig(
                raw.decode("utf-8")
            ).encode("utf-8")
            changed[relative] = "extends and package path aliases"
            continue

        if Path(relative).suffix not in TEXT_EXTENSIONS:
            expected[relative] = raw
            continue

        try:
            original = raw.decode("utf-8")
        except UnicodeDecodeError:
            expected[relative] = raw
            continue

        transformed, counts = replace_package_specifiers(original)
        expected[relative] = transformed.encode("utf-8")

        if transformed != original:
            changed[relative] = ", ".join(
                f"{old} -> {PACKAGE_MAP[old]} ({count})"
                for old, count in counts.items()
            )

    return expected, changed


def check_source_inventory() -> None:
    if not SOURCE.is_dir():
        fail(f"Upstream package directory not found: {SOURCE}")

    actual = inventory(SOURCE)
    if actual != EXPECTED_SET:
        show_difference(actual, EXPECTED_SET)
        fail(
            f"Upstream inventory mismatch: expected {len(EXPECTED_SET)}, "
            f"found {len(actual)}"
        )

    log(f"Upstream inventory PASS ({len(actual)} files)")


def prepare_target(expected: dict[str, bytes]) -> None:
    if not TARGET.exists():
        shutil.copytree(SOURCE, TARGET)
        log("Package copied to target")
        return

    actual = inventory(TARGET)
    if actual != EXPECTED_SET:
        show_difference(actual, EXPECTED_SET)
        fail("Existing target inventory differs; refusing to overwrite")

    manifest_source = (SOURCE / "package.json").read_text(encoding="utf-8")
    previous_manifest = migrate_manifest(
        manifest_source, migrate_peer_meta=False
    ).encode("utf-8")

    for relative, expected_bytes in expected.items():
        target_path = TARGET / relative
        source_bytes = (SOURCE / relative).read_bytes()
        current_bytes = target_path.read_bytes()

        allowed = {source_bytes, expected_bytes}

        # The previous run migrated dependency sections but omitted
        # peerDependenciesMeta keys. Accept only that exact intermediate state.
        if relative == "package.json":
            allowed.add(previous_manifest)

        if current_bytes not in allowed:
            fail(
                f"Existing target has unexpected modifications: {relative}"
            )

    log("Existing target inventory and file contents PASS")


def apply_expected(
    expected: dict[str, bytes],
    changed: dict[str, str],
) -> None:
    for relative, content in expected.items():
        target_path = TARGET / relative
        target_path.parent.mkdir(parents=True, exist_ok=True)

        if target_path.read_bytes() != content:
            target_path.write_bytes(content)
            if relative in changed:
                log(f"  {relative}: migrated ({changed[relative]})")


def verify_inventory() -> None:
    actual = inventory(TARGET)
    if actual != EXPECTED_SET:
        show_difference(actual, EXPECTED_SET)
        fail("Target file inventory verification failed")

    log(f"File inventory PASS ({len(actual)} files)")


def verify_manifest() -> None:
    source_text = (SOURCE / "package.json").read_text(encoding="utf-8")
    expected = json.loads(migrate_manifest(source_text))
    actual = json.loads((TARGET / "package.json").read_text(encoding="utf-8"))

    if actual != expected:
        fail("Target package.json differs from expected migrated manifest")

    if actual.get("name") != "docs-mdx":
        fail("Package name is not docs-mdx")

    peer_meta = actual.get("peerDependenciesMeta", {})
    if "@fumadocs/satteri" in peer_meta:
        fail("Old @fumadocs/satteri key remains in peerDependenciesMeta")
    if "docs-satteri" not in peer_meta:
        fail("docs-satteri peerDependenciesMeta entry is missing")

    log("Package identity, workspace dependencies and peer metadata PASS")


def verify_tsconfig() -> None:
    expected = json.loads(migrate_tsconfig(
        (SOURCE / "tsconfig.json").read_text(encoding="utf-8")
    ))
    actual = json.loads((TARGET / "tsconfig.json").read_text(encoding="utf-8"))

    if actual != expected:
        fail("Target tsconfig.json differs from expected migration")

    log("TypeScript configuration and path aliases PASS")


def verify_expected_contents(expected: dict[str, bytes]) -> None:
    for relative, content in expected.items():
        if (TARGET / relative).read_bytes() != content:
            fail(f"Migrated file content mismatch: {relative}")

    log("Migrated source/config contents PASS")


def verify_old_references() -> None:
    remaining: list[str] = []

    for path in TARGET.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_EXTENSIONS:
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        for old in PACKAGE_MAP:
            pattern = re.compile(
                rf"(?<![A-Za-z0-9_@./-]){re.escape(old)}(?=(?:/|['\"`]))"
            )
            if pattern.search(content):
                remaining.append(
                    f"{path.relative_to(TARGET)}: {old}"
                )

    if remaining:
        for item in remaining:
            log(f"Unmigrated reference: {item}")
        fail("Old package references remain in target")

    log("Source and configuration package references PASS")


def verify_unchanged_files(expected: dict[str, bytes]) -> None:
    migrated = {
        relative
        for relative, content in expected.items()
        if content != (SOURCE / relative).read_bytes()
    }

    for relative in EXPECTED_SET - migrated:
        if sha256(SOURCE / relative) != sha256(TARGET / relative):
            fail(f"Unexpected modification to upstream file: {relative}")

    log("Unmodified upstream files PASS")


def update_lockfile() -> None:
    log("$ pnpm install --lockfile-only")

    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    for line in result.stdout.splitlines():
        log(line)

    if result.returncode != 0:
        fail(f"pnpm install --lockfile-only failed ({result.returncode})")

    lockfile = ROOT / "pnpm-lock.yaml"
    if not lockfile.is_file():
        fail("pnpm-lock.yaml not found")

    content = lockfile.read_text(encoding="utf-8")

    if not re.search(r"(?m)^  packages/docs-mdx:\s*$", content):
        fail("docs-mdx importer not found in pnpm-lock.yaml")

    if re.search(r"(?m)^  packages/fumadocs-mdx:\s*$", content):
        fail("Old fumadocs-mdx importer remains in pnpm-lock.yaml")

    log("Lockfile importer PASS")


def main() -> int:
    LOG.write_text("", encoding="utf-8")

    log("=" * 72)
    log("Migration: fumadocs-mdx -> docs-mdx")
    log(f"Repository: {ROOT}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 72)

    try:
        log("[1/6] Checking upstream inventory")
        check_source_inventory()

        log("[2/6] Preparing expected package contents")
        expected, changed = prepare_expected_contents()
        log(f"Expected package contents prepared ({len(expected)} files)")

        for relative, description in sorted(changed.items()):
            log(f"  {relative}: {description}")

        log("[3/6] Preparing target package")
        prepare_target(expected)

        log("[4/6] Applying migration")
        apply_expected(expected, changed)

        log("[5/6] Verifying migration")
        verify_inventory()
        verify_manifest()
        verify_tsconfig()
        verify_expected_contents(expected)
        verify_old_references()
        verify_unchanged_files(expected)

        log("[6/6] Updating pnpm lockfile")
        update_lockfile()

        log("=" * 72)
        log("SUCCESS: fumadocs-mdx -> docs-mdx")
        log("=" * 72)
        return 0

    except Exception as error:
        log(f"FAILED: {error}")
        log("Migration stopped; inspect the checks above before proceeding.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
