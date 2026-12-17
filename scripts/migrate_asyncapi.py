
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/asyncapi"
TARGET = ROOT / "packages/docs-asyncapi"
LOG = ROOT / "1.txt"

OLD_NAME = "@fumadocs/asyncapi"
NEW_NAME = "docs-asyncapi"

EXPECTED_FILES = set("""
.oxlintrc.json
CHANGELOG.md
css/preset.css
package.json
registry/index.ts
src/codegen/index.ts
src/codegen/javascript.ts
src/codegen/python.ts
src/codegen/utils.ts
src/generate-file.ts
src/i18n.ts
src/index.browser.ts
src/index.ts
src/operation.tsx
src/playground.tsx
src/press.tsx
src/registry/page.tsx
src/server/index.tsx
src/types.ts
src/types/asyncapi-3.ts
src/ui/bindings/index.tsx
src/ui/bindings/protocols/amqp.tsx
src/ui/bindings/protocols/googlepubsub.tsx
src/ui/bindings/protocols/http.tsx
src/ui/bindings/protocols/ibmmq.tsx
src/ui/bindings/protocols/index.ts
src/ui/bindings/protocols/jms.tsx
src/ui/bindings/protocols/kafka.tsx
src/ui/bindings/protocols/mqtt.tsx
src/ui/bindings/protocols/mqtt5.tsx
src/ui/bindings/protocols/nats.tsx
src/ui/bindings/protocols/pulsar.tsx
src/ui/bindings/protocols/ros2.tsx
src/ui/bindings/protocols/sns.tsx
src/ui/bindings/protocols/solace.tsx
src/ui/bindings/protocols/sqs.tsx
src/ui/bindings/protocols/unknown.tsx
src/ui/bindings/protocols/ws.tsx
src/ui/bindings/shared.tsx
src/ui/components/codeblock.tsx
src/ui/components/direction.tsx
src/ui/components/heading.tsx
src/ui/components/markdown.tsx
src/ui/components/message-name.tsx
src/ui/components/schema.tsx
src/ui/components/server-select.tsx
src/ui/index.tsx
src/ui/operation/auth.tsx
src/ui/operation/connection.tsx
src/ui/operation/examples.tsx
src/ui/operation/index.tsx
src/ui/operation/messages.tsx
src/ui/operation/parameters.tsx
src/ui/operation/reply.tsx
src/ui/operation/section.tsx
src/ui/operation/usage.tsx
src/ui/playground/connection.tsx
src/ui/playground/index.tsx
src/ui/playground/messages.tsx
src/ui/press.tsx
src/utils/cn.ts
src/utils/create-page.tsx
src/utils/document/dereference.ts
src/utils/document/load.ts
src/utils/get-example-messages.ts
src/utils/pages/builder.ts
src/utils/pages/preset-auto.ts
src/utils/pages/to-markdown.ts
src/utils/pages/to-static-data.ts
src/utils/pages/to-text.ts
src/utils/schema.ts
src/utils/server-url.ts
src/utils/string-utils.ts
src/utils/traits.ts
src/utils/typescript.ts
src/utils/use-server.tsx
test/__snapshots__/codegen.test.ts.snap
test/__snapshots__/index.test.ts.snap
test/codegen.test.ts
test/fixtures/streetlights.yaml
test/index.test.ts
test/playground.test.tsx
test/press.test.tsx
test/traits.test.ts
test/utils.test.ts
tsconfig.json
tsdown.config.ts
vitest.config.ts
""".split())

DEPENDENCY_RENAMES = {
    "@fumadocs/json-schema": "docs-json-schema",
    "@fumari/stf": "docs-stf",
    "fumadocs-core": "docs-core",
    "fumadocs-ui": "docs-ui",
    "shared-api": "docs-shared-api",
    "tsconfig": "docs-tsconfig",
}

SOURCE_RENAMES = {
    "@fumadocs/json-schema": "docs-json-schema",
    "@fumari/stf": "docs-stf",
    "fumadocs-core": "docs-core",
    "fumadocs-ui": "docs-ui",
    "shared-api": "docs-shared-api",
}

CONFIG_RENAMES = {
    "../shared/": "../docs-shared/",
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
            if old not in dependencies:
                continue

            if new in dependencies:
                fail(
                    f"Duplicate dependency in {section}: "
                    f"{old} and {new}"
                )

            dependencies[new] = dependencies.pop(old)

    data["name"] = NEW_NAME
    return data


def expected_tsconfig(source_data: dict) -> dict:
    data = json.loads(json.dumps(source_data))

    if data.get("extends") != "tsconfig/react-library.json":
        fail(
            "Unexpected tsconfig extends: "
            f"{data.get('extends')!r}"
        )

    data["extends"] = "docs-tsconfig/react-library.json"
    return data


def is_code_file(relative: str) -> bool:
    path = Path(relative)

    return (
        relative.startswith("src/")
        or relative.startswith("registry/")
    ) and path.suffix in {".ts", ".tsx", ".js", ".jsx", ".mjs"}


def expected_text(relative: str, source_text: str) -> str:
    if relative == "tsconfig.json":
        return (
            json.dumps(
                expected_tsconfig(json.loads(source_text)),
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )

    result = source_text

    if is_code_file(relative):
        for old, new in SOURCE_RENAMES.items():
            result = result.replace(old, new)

    if relative == "tsdown.config.ts":
        for old, new in CONFIG_RENAMES.items():
            result = result.replace(old, new)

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

    for old in SOURCE_RENAMES:
        count = 0

        for relative in EXPECTED_FILES:
            if is_code_file(relative):
                content = (SOURCE / relative).read_text(
                    encoding="utf-8"
                )
                count += content.count(old)

        log(f"Source reference count: {old} = {count}")

    config = (SOURCE / "tsdown.config.ts").read_text(
        encoding="utf-8"
    )

    for old in CONFIG_RENAMES:
        log(
            f"Build path reference count: "
            f"{old} = {config.count(old)}"
        )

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
                "Existing target inventory mismatch; "
                "refusing to overwrite\n"
                f"Missing: {missing}\n"
                f"Unexpected: {unexpected}"
            )

        log("Existing target inventory: PASS")
        return

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE, TARGET)

    log(f"Copied complete package to {TARGET}")


def apply_json() -> None:
    source_data = read_json(SOURCE / "package.json")
    expected_data = expected_manifest(source_data)
    current_data = read_json(TARGET / "package.json")

    if current_data == expected_data:
        log("Already migrated: package.json")
        return

    if current_data != source_data:
        fail(
            "package.json differs from upstream "
            "and expected migration result"
        )

    write_json(TARGET / "package.json", expected_data)
    log("Migrated: package.json")


def apply_file(relative: str) -> bool:
    source_path = SOURCE / relative
    target_path = TARGET / relative

    source_text = source_path.read_text(encoding="utf-8")
    expected = expected_text(relative, source_text)
    current = target_path.read_text(encoding="utf-8")

    if current == expected:
        return False

    if current != source_text:
        fail(
            f"{relative} differs from both upstream "
            "and expected migration result"
        )

    target_path.write_text(expected, encoding="utf-8")
    return True


def apply_sources() -> None:
    changed = []

    for relative in sorted(EXPECTED_FILES):
        if relative == "package.json":
            continue

        if (
            relative == "tsconfig.json"
            or relative == "tsdown.config.ts"
            or is_code_file(relative)
        ):
            if apply_file(relative):
                changed.append(relative)

    for relative in changed:
        log(f"Migrated: {relative}")

    log(
        f"Source/config migration: PASS "
        f"({len(changed)} files changed)"
    )


def verify() -> None:
    if inventory(TARGET) != EXPECTED_FILES:
        fail("File inventory verification failed")

    log(f"File inventory: PASS ({len(EXPECTED_FILES)} files)")

    # package.json 必须单独验证，不能按普通源码文本比较。
    expected_data = expected_manifest(
        read_json(SOURCE / "package.json")
    )

    if read_json(TARGET / "package.json") != expected_data:
        fail("Migration verification failed: package.json")

    log("Package identity and workspace dependencies: PASS")

    expected_config = expected_tsconfig(
        read_json(SOURCE / "tsconfig.json")
    )

    if read_json(TARGET / "tsconfig.json") != expected_config:
        fail("Migration verification failed: tsconfig.json")

    log("TypeScript configuration: PASS")

    for relative in sorted(EXPECTED_FILES):
        source_path = SOURCE / relative
        target_path = TARGET / relative

        if relative == "package.json":
            continue

        if (
            relative == "tsconfig.json"
            or relative == "tsdown.config.ts"
            or is_code_file(relative)
        ):
            source_text = source_path.read_text(
                encoding="utf-8"
            )
            expected = expected_text(relative, source_text)
            actual = target_path.read_text(encoding="utf-8")

            if actual != expected:
                fail(
                    f"Migration verification failed: {relative}"
                )
        elif digest(source_path) != digest(target_path):
            fail(
                f"Unmodified upstream file changed: {relative}"
            )

    log("Source package references: PASS")
    log("Build relative paths: PASS")
    log("CSS, registry, tests and snapshots preserved: PASS")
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

    if "  packages/docs-asyncapi:" not in content:
        fail(
            "Lockfile importer not found: "
            "packages/docs-asyncapi"
        )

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
