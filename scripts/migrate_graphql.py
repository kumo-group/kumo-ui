
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/graphql"
TARGET = ROOT / "packages/docs-graphql"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-graphql"
NEW_NAME = "docs-graphql"

PACKAGE_MAP = {
    "docs-json-schema": "docs-json-schema",
    "docs-stf": "docs-stf",
    "docs-core": "docs-core",
    "docs-ui": "docs-ui",
    "docs-shared-api": "docs-shared-api",
    "docs-tsconfig": "docs-tsconfig",
}

EXPECTED_FILES = """
.oxlintrc.json
CHANGELOG.md
README.md
css/preset.css
package.json
registry/index.ts
src/codegen/csharp.ts
src/codegen/curl.ts
src/codegen/go.ts
src/codegen/index.ts
src/codegen/java.ts
src/codegen/javascript.ts
src/codegen/python.ts
src/codegen/rust.ts
src/i18n.ts
src/index.ts
src/operation.tsx
src/playground/fetcher.ts
src/playground/index.ts
src/playground/json-schema.ts
src/playground/storage.ts
src/playground/subscription.ts
src/playground/use-playground.ts
src/playground/variables.ts
src/press.tsx
src/registry/page.tsx
src/server/index.tsx
src/type-docs.tsx
src/types.ts
src/ui/components/badge.tsx
src/ui/components/chip.tsx
src/ui/components/code-editor.tsx
src/ui/components/code-usage.ts
src/ui/components/codeblock.tsx
src/ui/components/directive.tsx
src/ui/components/heading.tsx
src/ui/components/markdown.tsx
src/ui/components/schema.tsx
src/ui/components/section.tsx
src/ui/components/type-annotation.tsx
src/ui/index.tsx
src/ui/operation/bar.tsx
src/ui/operation/examples.tsx
src/ui/operation/index.tsx
src/ui/playground/errors.tsx
src/ui/playground/events.tsx
src/ui/playground/index.tsx
src/ui/playground/request-panel.tsx
src/ui/playground/response-panel.tsx
src/ui/press.tsx
src/ui/schema-ui.tsx
src/ui/type-docs/index.tsx
src/utils/build-schema.ts
src/utils/cn.ts
src/utils/create-page.tsx
src/utils/example.ts
src/utils/examples.ts
src/utils/generate-schema-ui.tsx
src/utils/load-schema.ts
src/utils/pages.ts
src/utils/schema.ts
src/utils/sdl.ts
src/utils/to-markdown.ts
src/utils/to-static-data.ts
test/__snapshots__/index.test.ts.snap
test/__snapshots__/schema-ui.test.tsx.snap
test/codegen.test.ts
test/example.test.ts
test/examples.test.ts
test/fixtures/examples.graphql
test/fixtures/store.graphql
test/index.test.ts
test/markdown.test.ts
test/out/markdown/file.md
test/out/markdown/operation.md
test/out/markdown/type.md
test/out/samples/customer.cs
test/out/samples/customer.go
test/out/samples/customer.java
test/out/samples/customer.js
test/out/samples/customer.py
test/out/samples/customer.rs
test/out/samples/customer.sh
test/out/samples/no-variables.cs
test/out/samples/no-variables.go
test/out/samples/no-variables.java
test/out/samples/no-variables.js
test/out/samples/no-variables.py
test/out/samples/no-variables.rs
test/out/samples/no-variables.sh
test/out/samples/tricky.cs
test/out/samples/tricky.go
test/out/samples/tricky.java
test/out/samples/tricky.js
test/out/samples/tricky.py
test/out/samples/tricky.rs
test/out/samples/tricky.sh
test/playground.test.ts
test/press.test.tsx
test/render.test.tsx
test/schema-ui.test.tsx
test/sdl.test.ts
test/subscription.test.ts
test/usage.test.tsx
tsconfig.json
tsdown.config.ts
vitest.config.ts
""".strip().splitlines()

EXPECTED_SET = set(EXPECTED_FILES)


def log(message: str) -> None:
    line = f"[{__import__('datetime').datetime.now().astimezone().isoformat(timespec='seconds')}] {message}"
    print(line)
    with LOG.open("a", encoding="utf-8") as stream:
        stream.write(line + "\n")


def fail(message: str) -> None:
    raise RuntimeError(message)


def inventory(directory: Path) -> set[str]:
    return {
        path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file()
    }


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def replace_exact(
    content: str,
    old: str,
    new: str,
    expected: int,
    description: str,
) -> str:
    actual = content.count(old)
    if actual != expected:
        fail(
            f"{description}: expected {expected} occurrences of "
            f"{old!r}, found {actual}"
        )
    result = content.replace(old, new)
    log(f"  {description}: {old} -> {new} ({actual} occurrences)")
    return result


def replace_module_specifiers(content: str) -> tuple[str, dict[str, int]]:
    """
    Replace package names only when they are the beginning of a quoted
    module specifier, e.g. 'docs-core/source'.

    Relative paths and ordinary prose are not changed here.
    """
    counts = {old: 0 for old in PACKAGE_MAP}
    pattern = re.compile(r"""(?P<quote>['"])(?P<value>[^'"]*)(?P=quote)""")

    def replace(match: re.Match) -> str:
        quote = match.group("quote")
        value = match.group("value")

        for old, new in PACKAGE_MAP.items():
            if value == old or value.startswith(old + "/"):
                counts[old] += 1
                value = new + value[len(old):]
                break

        return quote + value + quote

    return pattern.sub(replace, content), counts


def expected_manifest() -> dict:
    path = SOURCE / "package.json"
    manifest = read_json(path)

    if manifest.get("name") != OLD_NAME:
        fail(
            f"package.json name mismatch: expected {OLD_NAME!r}, "
            f"found {manifest.get('name')!r}"
        )

    manifest["name"] = NEW_NAME

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        dependencies = manifest.get(section, {})
        for old, new in PACKAGE_MAP.items():
            if old in dependencies:
                if new in dependencies:
                    fail(
                        f"package.json {section}: both {old!r} and "
                        f"{new!r} already exist"
                    )
                dependencies[new] = dependencies.pop(old)

    return manifest


def expected_tsconfig() -> dict:
    config = read_json(SOURCE / "tsconfig.json")
    old = config.get("extends")

    if old != "docs-tsconfig/react-library.json":
        fail(f"Unexpected docs-tsconfig extends: {old!r}")

    config["extends"] = "docs-tsconfig/react-library.json"
    return config


def expected_registry() -> str:
    path = SOURCE / "registry/index.ts"
    content = path.read_text(encoding="utf-8")

    # Registry dependencies are package-name object keys.
    for old, new in {
        "docs-core": "docs-core",
        "docs-ui": "docs-ui",
        "docs-graphql": "docs-graphql",
        "docs-json-schema": "docs-json-schema",
        "docs-stf": "docs-stf",
    }.items():
        content = replace_exact(
            content,
            f"'{old}': null",
            f"'{new}': null",
            1,
            f"registry dependency {old}",
        )

    return content


def expected_tsdown() -> str:
    path = SOURCE / "tsdown.config.ts"
    content = path.read_text(encoding="utf-8")

    # Relative imports to the docs-shared package.
    content = replace_exact(
        content,
        "../docs-shared/",
        "../docs-shared/",
        2,
        "tsdown docs-shared imports",
    )

    # The docs-shared-api source directory is embedded in a relative path.
    content = replace_exact(
        content,
        "../docs-shared-api/",
        "../docs-shared-api/",
        1,
        "tsdown docs-shared-api relative path",
    )

    # The package name in onlyBundle is a separate occurrence.
    content = replace_exact(
        content,
        "'docs-shared-api'",
        "'docs-shared-api'",
        1,
        "tsdown docs-shared-api bundle dependency",
    )

    return content


def expected_readme() -> str:
    path = SOURCE / "README.md"
    content = path.read_text(encoding="utf-8")

    content = replace_exact(
        content,
        OLD_NAME,
        NEW_NAME,
        4,
        "README package self references",
    )

    content = replace_exact(
        content,
        "docs-core",
        "docs-core",
        1,
        "README core package reference",
    )

    return content


def prepare_expected_texts() -> dict[str, str]:
    expected: dict[str, str] = {}

    expected["registry/index.ts"] = expected_registry()
    expected["tsdown.config.ts"] = expected_tsdown()
    expected["README.md"] = expected_readme()

    # Update package specifiers in package source files only.
    source_counts = {old: 0 for old in PACKAGE_MAP}

    for path in sorted((SOURCE / "src").rglob("*")):
        if not path.is_file() or path.suffix not in {
            ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"
        }:
            continue

        relative = path.relative_to(SOURCE).as_posix()
        original = path.read_text(encoding="utf-8")
        migrated, counts = replace_module_specifiers(original)

        for package, count in counts.items():
            source_counts[package] += count

        if migrated != original:
            expected[relative] = migrated

    for package, count in source_counts.items():
        log(f"  src module references: {package} -> {PACKAGE_MAP[package]} ({count})")

    return expected


def ensure_upstream() -> None:
    if not SOURCE.is_dir():
        fail(f"Upstream package directory does not exist: {SOURCE}")

    actual = inventory(SOURCE)
    if actual != EXPECTED_SET:
        missing = sorted(EXPECTED_SET - actual)
        unexpected = sorted(actual - EXPECTED_SET)
        if missing:
            log("Missing upstream files:")
            for item in missing:
                log(f"  - {item}")
        if unexpected:
            log("Unexpected upstream files:")
            for item in unexpected:
                log(f"  + {item}")
        fail(
            f"Upstream inventory mismatch: expected {len(EXPECTED_SET)}, "
            f"found {len(actual)}"
        )

    log(f"Upstream inventory PASS ({len(actual)} files)")

    manifest = read_json(SOURCE / "package.json")
    if manifest.get("name") != OLD_NAME:
        fail(f"Unexpected upstream package name: {manifest.get('name')!r}")

    docs-tsconfig = read_json(SOURCE / "tsconfig.json")
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        fail(f"Unexpected upstream docs-tsconfig extends: {tsconfig.get('extends')!r}")

    log("Package metadata precheck PASS")
    log("TypeScript configuration precheck PASS")


def prepare_target() -> None:
    if TARGET.exists():
        if not TARGET.is_dir():
            fail(f"Target exists but is not a directory: {TARGET}")

        actual = inventory(TARGET)
        if actual != EXPECTED_SET:
            missing = sorted(EXPECTED_SET - actual)
            unexpected = sorted(actual - EXPECTED_SET)
            if missing:
                log("Existing target is missing files:")
                for item in missing:
                    log(f"  - {item}")
            if unexpected:
                log("Existing target has unexpected files:")
                for item in unexpected:
                    log(f"  + {item}")
            fail("Existing target inventory differs from upstream; refusing to overwrite")

        log("Existing target inventory PASS")
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE, TARGET)
        log("Package copied to target")


def apply_json(relative: str, expected: dict) -> None:
    source_value = read_json(SOURCE / relative)
    target_path = TARGET / relative

    if target_path.exists():
        current = read_json(target_path)
        if current == expected:
            log(f"  {relative}: already migrated")
            return
        if current != source_value:
            fail(f"{relative}: target differs from both upstream and expected content")

    write_json(target_path, expected)
    log(f"  {relative}: migrated")


def apply_text(relative: str, expected: str) -> None:
    source_text = (SOURCE / relative).read_text(encoding="utf-8")
    target_path = TARGET / relative

    if target_path.exists():
        current = target_path.read_text(encoding="utf-8")
        if current == expected:
            log(f"  {relative}: already migrated")
            return
        if current != source_text:
            fail(f"{relative}: target differs from both upstream and expected content")

    target_path.write_text(expected, encoding="utf-8")
    log(f"  {relative}: migrated")


def verify_package_references() -> None:
    # Confirm that package source files no longer contain old module specifiers.
    pattern = re.compile(r"""['"]([^'"]+)['"]""")

    for path in (TARGET / "src").rglob("*"):
        if not path.is_file() or path.suffix not in {
            ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"
        }:
            continue

        content = path.read_text(encoding="utf-8")
        for match in pattern.finditer(content):
            value = match.group(1)
            for old in PACKAGE_MAP:
                if value == old or value.startswith(old + "/"):
                    fail(
                        f"Unmigrated module specifier in "
                        f"{path.relative_to(TARGET)}: {value!r}"
                    )

    log("Source package references PASS")


def verify_registry() -> None:
    content = (TARGET / "registry/index.ts").read_text(encoding="utf-8")

    for old in (
        "docs-core",
        "docs-ui",
        "docs-graphql",
        "docs-json-schema",
        "docs-stf",
    ):
        if re.search(r"['\"]" + re.escape(old) + r"['\"]\s*:", content):
            fail(f"Unmigrated registry dependency key: {old}")

    log("Registry dependency references PASS")


def verify_expected_texts(expected_texts: dict[str, str]) -> None:
    for relative, expected in expected_texts.items():
        actual = (TARGET / relative).read_text(encoding="utf-8")
        if actual != expected:
            fail(f"Expected migrated content mismatch: {relative}")

    log("Migrated source/config contents PASS")


def verify_unchanged_files(expected_texts: dict[str, str]) -> None:
    modified = set(expected_texts) | {"package.json", "tsconfig.json"}

    for relative in sorted(EXPECTED_SET - modified):
        source_path = SOURCE / relative
        target_path = TARGET / relative

        if digest(source_path) != digest(target_path):
            fail(f"Unexpected upstream file modification: {relative}")

    log("Unmodified upstream files PASS")


def verify_inventory() -> None:
    actual = inventory(TARGET)
    if actual != EXPECTED_SET:
        fail(
            f"Target inventory mismatch: expected {len(EXPECTED_SET)}, "
            f"found {len(actual)}"
        )

    log(f"File inventory PASS ({len(actual)} files)")


def verify_manifest(expected: dict) -> None:
    actual = read_json(TARGET / "package.json")
    if actual != expected:
        fail("Migrated package.json does not match expected metadata")

    if actual.get("name") != NEW_NAME:
        fail(f"Incorrect target package name: {actual.get('name')!r}")

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        dependencies = actual.get(section, {})
        for old, new in PACKAGE_MAP.items():
            if old in dependencies:
                fail(f"Old workspace dependency remains: {section}.{old}")
            if new in dependencies:
                source_dependencies = read_json(SOURCE / "package.json").get(section, {})
                if old in source_dependencies:
                    if dependencies[new] != source_dependencies[old]:
                        fail(f"Dependency version changed unexpectedly: {new}")

    log("Package identity and workspace dependencies PASS")


def verify_tsconfig(expected: dict) -> None:
    actual = read_json(TARGET / "tsconfig.json")
    if actual != expected:
        fail("Migrated tsconfig.json does not match expected configuration")

    log("TypeScript configuration PASS")


def verify_lockfile() -> None:
    lock_path = ROOT / "pnpm-lock.yaml"
    if not lock_path.exists():
        fail("pnpm-lock.yaml not found")

    content = lock_path.read_text(encoding="utf-8")
    importer = "  packages/docs-graphql:\n"

    if importer not in content:
        fail("Lockfile importer packages/docs-graphql was not generated")

    section_start = content.index(importer)
    next_section = content.find("\n  ", section_start + len(importer))
    section = content[section_start:] if next_section < 0 else content[section_start:next_section]

    for old in PACKAGE_MAP:
        if re.search(r"^\s{4}" + re.escape(old) + r":", section, re.MULTILINE):
            fail(f"Old workspace dependency remains in lockfile importer: {old}")

    if re.search(r"^\s{4}" + re.escape(OLD_NAME) + r":", section, re.MULTILINE):
        fail(f"Old package identity remains in lockfile importer: {OLD_NAME}")

    log("Lockfile importer PASS")


def run_command(command: list[str]) -> None:
    log("$ " + " ".join(command))
    process = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    output = process.stdout or ""
    if output:
        for line in output.rstrip().splitlines():
            log(line)

    if process.returncode != 0:
        fail(f"Command failed with exit code {process.returncode}: {' '.join(command)}")


def main() -> int:
    log("=" * 72)
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Repository: {ROOT}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 72)

    log("[1/6] Checking upstream inventory")
    ensure_upstream()

    log("[2/6] Preparing expected package contents")
    expected_pkg = expected_manifest()
    expected_tsconfig_value = expected_tsconfig()
    expected_texts = prepare_expected_texts()

    log("Expected package contents prepared")

    log("[3/6] Preparing target package")
    prepare_target()

    log("[4/6] Applying migration")
    apply_json("package.json", expected_pkg)
    apply_json("tsconfig.json", expected_tsconfig_value)

    for relative, expected in sorted(expected_texts.items()):
        apply_text(relative, expected)

    log("[5/6] Verifying migration")
    verify_inventory()
    verify_manifest(expected_pkg)
    verify_tsconfig(expected_tsconfig_value)
    verify_expected_texts(expected_texts)
    verify_package_references()
    verify_registry()
    verify_unchanged_files(expected_texts)

    log("[6/6] Updating pnpm lockfile")
    run_command(["pnpm", "install", "--lockfile-only"])
    verify_lockfile()

    log("=" * 72)
    log(f"SUCCESS: {OLD_NAME} -> {NEW_NAME}")
    log("=" * 72)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        log(f"ERROR: {error}")
        sys.exit(1)
