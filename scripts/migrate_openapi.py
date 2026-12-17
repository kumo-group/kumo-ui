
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
SOURCE = ROOT / "fumadocs-dev/packages/openapi"
TARGET = ROOT / "packages/docs-openapi"
LOG = ROOT / "1.txt"

OLD_NAME = "fumadocs-openapi"
NEW_NAME = "docs-openapi"

PACKAGE_MAP = {
    "@fumadocs/json-schema": "docs-json-schema",
    "@fumari/stf": "docs-stf",
    "fumadocs-core": "docs-core",
    "fumadocs-ui": "docs-ui",
    "shared-api": "docs-shared-api",
    "tsconfig": "docs-tsconfig",
    "fumadocs-openapi": "docs-openapi",
}

EXPECTED_FILES = """
.oxlintrc.json
CHANGELOG.md
css/preset.css
package.json
registry/index.ts
src/generate-file.ts
src/i18n.ts
src/index.browser.ts
src/index.ts
src/operation.tsx
src/playground/auth.tsx
src/playground/fetcher.ts
src/playground/index.ts
src/playground/use-playground.tsx
src/press.tsx
src/registry/page.tsx
src/requests/generators/all.ts
src/requests/generators/csharp.ts
src/requests/generators/curl.ts
src/requests/generators/go.ts
src/requests/generators/index.ts
src/requests/generators/java.ts
src/requests/generators/javascript.ts
src/requests/generators/python.ts
src/requests/generators/ruby.ts
src/requests/generators/rust.ts
src/requests/index.ts
src/requests/media/adapter.ts
src/requests/media/encode.ts
src/requests/media/resolve-adapter.ts
src/requests/string-utils.ts
src/requests/types.ts
src/server/index.tsx
src/server/oauth.ts
src/server/proxy.ts
src/types.ts
src/types/openapi.ts
src/ui/base.tsx
src/ui/components/codeblock.tsx
src/ui/components/endpoint.tsx
src/ui/components/heading.tsx
src/ui/components/markdown.tsx
src/ui/components/method-label.tsx
src/ui/components/schema.tsx
src/ui/index.tsx
src/ui/operation/index.tsx
src/ui/operation/usage-tabs.tsx
src/ui/playground/client.tsx
src/ui/playground/components/auth.tsx
src/ui/playground/components/request-panel.tsx
src/ui/playground/components/response-panel.tsx
src/ui/playground/components/result-display.tsx
src/ui/playground/components/server-select.tsx
src/ui/playground/components/url-bar.tsx
src/ui/press.tsx
src/ui/scalar/client.tsx
src/ui/scalar/index.tsx
src/utils/cn.ts
src/utils/create-page.tsx
src/utils/document/dereference.ts
src/utils/document/load.ts
src/utils/get-example-requests.ts
src/utils/pages/builder.ts
src/utils/pages/preset-auto.ts
src/utils/pages/to-static-data.ts
src/utils/pages/to-text.ts
src/utils/schema.ts
src/utils/use-server.tsx
test/code-sample.test.ts
test/external-refs.test.ts
test/fixtures/double-oneof.yaml
test/fixtures/external-refs/category.yaml
test/fixtures/external-refs/email.yaml
test/fixtures/external-refs/mixed-root.yaml
test/fixtures/external-refs/nullable-email.yaml
test/fixtures/external-refs/pet.yaml
test/fixtures/external-refs/root.yaml
test/fixtures/external-refs/upgrade-root.yaml
test/fixtures/museum.yaml
test/fixtures/petstore.yaml
test/fixtures/products.yaml
test/fixtures/tag-hierarchy.yaml
test/fixtures/unkey.json
test/get-example-requests.test.ts
test/index.test.ts
test/media-adapter-resolve.test.ts
test/oauth.test.ts
test/operation.test.tsx
test/out/museum+petstore.md
test/out/museum-per-tag.md
test/out/petstore-per-operation.md
test/out/products-group-by-tag.md
test/out/products-with-index.md
test/out/products-with-meta+groupby.md
test/out/products-with-meta.md
test/out/samples/1.bash
test/out/samples/1.cs
test/out/samples/1.go
test/out/samples/1.java
test/out/samples/1.js
test/out/samples/1.py
test/out/samples/1.rb
test/out/samples/1.rs
test/out/samples/multipart.bash
test/out/samples/multipart.cs
test/out/samples/multipart.go
test/out/samples/multipart.java
test/out/samples/multipart.js
test/out/samples/multipart.py
test/out/samples/multipart.rb
test/out/samples/multipart.rs
test/out/samples/query.bash
test/out/samples/query.cs
test/out/samples/query.go
test/out/samples/query.java
test/out/samples/query.js
test/out/samples/query.py
test/out/samples/query.rb
test/out/samples/query.rs
test/out/samples/text.bash
test/out/samples/text.cs
test/out/samples/text.go
test/out/samples/text.java
test/out/samples/text.js
test/out/samples/text.py
test/out/samples/text.rb
test/out/samples/text.rs
test/out/tag-hierarchy.md
test/out/unkey-per-file.md
test/press.test.tsx
test/proxy.test.ts
test/select-labels.test.tsx
test/to-static-data.test.ts
test/utils.test.ts
tsconfig.json
tsdown.config.ts
types.d.ts
vitest.config.ts
""".strip().splitlines()

EXPECTED_SET = set(EXPECTED_FILES)


def log(message: str) -> None:
    line = f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {message}"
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

    log(f"  {description}: {old} -> {new} ({actual} occurrences)")
    return content.replace(old, new)


def replace_module_specifiers(content: str) -> tuple[str, dict[str, int]]:
    """
    Replace package names only at the beginning of quoted module specifiers.
    Examples:
      'fumadocs-core/source' -> 'docs-core/source'
      '@fumari/stf' -> 'docs-stf'

    Ordinary prose and unrelated string contents are not rewritten.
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
    manifest = read_json(SOURCE / "package.json")

    if manifest.get("name") != OLD_NAME:
        fail(
            f"Unexpected upstream package name: "
            f"{manifest.get('name')!r}"
        )

    manifest["name"] = NEW_NAME

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = manifest.get(section, {})

        for old, new in PACKAGE_MAP.items():
            if old not in dependencies:
                continue

            if new in dependencies:
                fail(
                    f"package.json {section}: both {old!r} "
                    f"and {new!r} already exist"
                )

            dependencies[new] = dependencies.pop(old)

    return manifest


def expected_tsconfig() -> dict:
    config = read_json(SOURCE / "tsconfig.json")

    if config.get("extends") != "tsconfig/react-library.json":
        fail(
            "Unexpected upstream tsconfig extends: "
            f"{config.get('extends')!r}"
        )

    config["extends"] = "docs-tsconfig/react-library.json"
    return config


def expected_registry() -> str:
    content = (SOURCE / "registry/index.ts").read_text(encoding="utf-8")

    registry_map = {
        "fumadocs-core": "docs-core",
        "fumadocs-ui": "docs-ui",
        "fumadocs-openapi": "docs-openapi",
        "@fumadocs/json-schema": "docs-json-schema",
        "@fumari/stf": "docs-stf",
    }

    for old, new in registry_map.items():
        content = replace_exact(
            content,
            f"'{old}': null",
            f"'{new}': null",
            1,
            f"registry dependency {old}",
        )

    return content


def expected_tsdown() -> str:
    content = (SOURCE / "tsdown.config.ts").read_text(encoding="utf-8")

    content = replace_exact(
        content,
        "../shared/",
        "../docs-shared/",
        2,
        "tsdown shared imports",
    )

    content = replace_exact(
        content,
        "../shared-api/",
        "../docs-shared-api/",
        1,
        "tsdown shared-api relative path",
    )

    content = replace_exact(
        content,
        "'shared-api'",
        "'docs-shared-api'",
        1,
        "tsdown shared-api bundle dependency",
    )

    return content


def prepare_expected_texts() -> dict[str, str]:
    expected: dict[str, str] = {
        "registry/index.ts": expected_registry(),
        "tsdown.config.ts": expected_tsdown(),
    }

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
        log(
            f"  src module references: {package} -> "
            f"{PACKAGE_MAP[package]} ({count})"
        )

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
            f"Upstream inventory mismatch: expected "
            f"{len(EXPECTED_SET)}, found {len(actual)}"
        )

    log(f"Upstream inventory PASS ({len(actual)} files)")

    manifest = read_json(SOURCE / "package.json")
    if manifest.get("name") != OLD_NAME:
        fail(f"Unexpected package identity: {manifest.get('name')!r}")

    tsconfig = read_json(SOURCE / "tsconfig.json")
    if tsconfig.get("extends") != "tsconfig/react-library.json":
        fail(
            "Unexpected upstream TypeScript config extends: "
            f"{tsconfig.get('extends')!r}"
        )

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

            fail(
                "Existing target inventory differs from upstream; "
                "refusing to overwrite"
            )

        log("Existing target inventory PASS")
        return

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
            fail(
                f"{relative}: target differs from both upstream "
                "and expected content"
            )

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
            fail(
                f"{relative}: target differs from both upstream "
                "and expected content"
            )

    target_path.write_text(expected, encoding="utf-8")
    log(f"  {relative}: migrated")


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

    source_manifest = read_json(SOURCE / "package.json")

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = actual.get(section, {})
        source_dependencies = source_manifest.get(section, {})

        for old, new in PACKAGE_MAP.items():
            if old in dependencies:
                fail(f"Old workspace dependency remains: {section}.{old}")

            if new in dependencies and old in source_dependencies:
                if dependencies[new] != source_dependencies[old]:
                    fail(f"Dependency version changed unexpectedly: {new}")

    log("Package identity and workspace dependencies PASS")


def verify_tsconfig(expected: dict) -> None:
    actual = read_json(TARGET / "tsconfig.json")

    if actual != expected:
        fail("Migrated tsconfig.json does not match expected configuration")

    log("TypeScript configuration PASS")


def verify_expected_texts(expected_texts: dict[str, str]) -> None:
    for relative, expected in expected_texts.items():
        actual = (TARGET / relative).read_text(encoding="utf-8")

        if actual != expected:
            fail(f"Migrated content mismatch: {relative}")

    log("Migrated source/config contents PASS")


def verify_source_references() -> None:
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

    old_keys = (
        "fumadocs-core",
        "fumadocs-ui",
        "fumadocs-openapi",
        "@fumadocs/json-schema",
        "@fumari/stf",
    )

    for old in old_keys:
        if re.search(
            r"['\"]" + re.escape(old) + r"['\"]\s*:",
            content,
        ):
            fail(f"Unmigrated registry dependency key: {old}")

    log("Registry dependency references PASS")


def verify_unchanged_files(expected_texts: dict[str, str]) -> None:
    modified = set(expected_texts) | {"package.json", "tsconfig.json"}

    for relative in sorted(EXPECTED_SET - modified):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            fail(f"Unexpected upstream file modification: {relative}")

    log("Unmodified upstream files PASS")


def verify_lockfile() -> None:
    lock_path = ROOT / "pnpm-lock.yaml"

    if not lock_path.exists():
        fail("pnpm-lock.yaml not found")

    content = lock_path.read_text(encoding="utf-8")

    importer_header = "  packages/docs-openapi:"
    if importer_header not in content:
        fail("Lockfile importer packages/docs-openapi was not generated")

    start = content.index(importer_header)
    next_importer = re.search(
        r"(?m)^  [^ \n][^\n]*:\s*$",
        content[start + len(importer_header):],
    )

    if next_importer:
        end = start + len(importer_header) + next_importer.start()
        section = content[start:end]
    else:
        section = content[start:]

    old_names = set(PACKAGE_MAP) | {OLD_NAME}

    for old in old_names:
        if re.search(
            r"(?m)^    " + re.escape(old) + r":\s*$",
            section,
        ):
            fail(f"Old workspace dependency remains in lockfile: {old}")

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
        fail(
            f"Command failed with exit code {process.returncode}: "
            f"{' '.join(command)}"
        )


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
    verify_source_references()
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
