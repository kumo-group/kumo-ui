
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/astro"
TARGET = ROOT / "packages/docs-astro"
LOG = ROOT / "1.txt"

EXPECTED_FILES = [
    "CHANGELOG.md",
    "package.json",
    "src/index.ts",
    "src/island-plugin.ts",
    "src/island.tsx",
    "src/loaders.ts",
    "src/mdx-runtime.ts",
    "src/navigation.ts",
    "src/shared.ts",
    "src/sitemap.ts",
    "src/source.ts",
    "src/virtual.d.ts",
    "test/fixtures/components.tsx",
    "test/island.test.ts",
    "test/loaders.test.ts",
    "test/source.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
]

PACKAGE_MAP = {
    "@fumadocs/astro": "docs-astro",
    "@fumadocs/satteri": "docs-satteri",
    "@fumari/oxc-wasm": "docs-oxc-wasm",
    "fumadocs-core": "docs-core",
    "fumadocs-ui": "docs-ui",
    "fumadocs-mdx": "docs-mdx",
    "tsconfig": "docs-tsconfig",
}

TEXT_EXTENSIONS = {
    ".md", ".mdx", ".json", ".ts", ".tsx", ".js", ".jsx",
    ".mjs", ".cjs", ".yaml", ".yml",
}

PATTERN = re.compile(
    r"(?<![A-Za-z0-9_.-])("
    + "|".join(
        re.escape(name)
        for name in sorted(PACKAGE_MAP, key=len, reverse=True)
    )
    + r")(?![A-Za-z0-9_.-])"
)


def log(message):
    line = (
        f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] "
        f"{message}"
    )
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def fail(message):
    log(f"ERROR: {message}")
    raise SystemExit(1)


def inventory(directory):
    return sorted(
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    )


def transform_text(content):
    return PATTERN.sub(lambda m: PACKAGE_MAP[m.group(0)], content)


def prepare_expected():
    expected = {}

    for relative in EXPECTED_FILES:
        source_file = SOURCE / relative

        if not source_file.is_file():
            fail(f"Missing upstream file: {relative}")

        original = source_file.read_bytes()

        if source_file.suffix in TEXT_EXTENSIONS:
            try:
                text = original.decode("utf-8")
            except UnicodeDecodeError:
                fail(f"Cannot decode expected text file: {relative}")

            migrated = transform_text(text).encode("utf-8")
            expected[relative] = migrated

            if migrated != original:
                old_counts = {}
                for old, new in PACKAGE_MAP.items():
                    count = text.count(old)
                    if count:
                        old_counts[old] = count

                log(f"  {relative}: {old_counts}")
        else:
            expected[relative] = original

    return expected


def prepare_target(expected):
    if not TARGET.exists():
        TARGET.mkdir(parents=True)
        log("Created target directory")
    elif not TARGET.is_dir():
        fail(f"Target exists but is not a directory: {TARGET}")

    actual = inventory(TARGET)
    expected_names = sorted(expected)

    if actual and actual != expected_names:
        missing = sorted(set(expected_names) - set(actual))
        extra = sorted(set(actual) - set(expected_names))
        fail(
            "Existing target inventory differs from upstream. "
            f"Missing={missing}; Extra={extra}"
        )

    # Existing files must be either original upstream content
    # or the exact expected migrated content.
    for relative in actual:
        target_file = TARGET / relative
        current = target_file.read_bytes()
        source_bytes = (SOURCE / relative).read_bytes()
        expected_bytes = expected[relative]

        if current not in (source_bytes, expected_bytes):
            fail(
                f"Existing target content differs from both source "
                f"and expected migration: {relative}"
            )

    log("Existing target inventory and file contents PASS")


def apply_migration(expected):
    for relative, content in expected.items():
        target_file = TARGET / relative
        target_file.parent.mkdir(parents=True, exist_ok=True)

        if target_file.exists() and target_file.read_bytes() == content:
            continue

        target_file.write_bytes(content)

    log("Package files copied and migrated")


def verify_inventory(expected):
    actual = inventory(TARGET)
    wanted = sorted(expected)

    if actual != wanted:
        fail(
            f"File inventory mismatch: expected {len(wanted)}, "
            f"got {len(actual)}"
        )

    for relative, content in expected.items():
        if (TARGET / relative).read_bytes() != content:
            fail(f"Expected migrated content mismatch: {relative}")

    log(f"File inventory PASS ({len(wanted)} files)")


def verify_manifest():
    import json

    manifest_path = TARGET / "package.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))

    if data.get("name") != "docs-astro":
        fail(f"Unexpected package name: {data.get('name')}")

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = data.get(section, {})
        for old, new in PACKAGE_MAP.items():
            if old in dependencies:
                fail(f"Old dependency key remains: {section}.{old}")

    if data.get("dependencies", {}).get("docs-satteri") != "workspace:^":
        fail("docs-satteri workspace dependency mismatch")

    if data.get("dependencies", {}).get("docs-oxc-wasm") != "workspace:^":
        fail("docs-oxc-wasm workspace dependency mismatch")

    if data.get("devDependencies", {}).get("docs-core") != "workspace:*":
        fail("docs-core workspace dependency mismatch")

    if data.get("devDependencies", {}).get("docs-ui") != "workspace:*":
        fail("docs-ui workspace dependency mismatch")

    if data.get("devDependencies", {}).get("docs-tsconfig") != "workspace:*":
        fail("docs-tsconfig workspace dependency mismatch")

    if data.get("peerDependencies", {}).get("docs-core") != "^16.18.3 || ^17.0.0":
        fail("docs-core peer dependency version range changed unexpectedly")

    peer_meta = data.get("peerDependenciesMeta", {})
    if "@types/mdx" not in peer_meta:
        fail("peerDependenciesMeta entry for @types/mdx missing")

    log("Package identity, workspace dependencies and peer dependencies PASS")


def verify_tsconfig():
    import json

    path = TARGET / "tsconfig.json"
    data = json.loads(path.read_text(encoding="utf-8"))

    if data.get("extends") != "docs-tsconfig/base.json":
        fail("tsconfig extends path was not migrated correctly")

    types = data.get("compilerOptions", {}).get("types", [])

    if "docs-ui/mdx" not in types:
        fail("docs-ui/mdx type reference missing")

    if "fumadocs-ui/mdx" in types:
        fail("Old fumadocs-ui/mdx type reference remains")

    log("TypeScript configuration and package paths PASS")


def verify_old_references():
    for relative in EXPECTED_FILES:
        path = TARGET / relative

        if path.suffix not in TEXT_EXTENSIONS:
            continue

        content = path.read_text(encoding="utf-8")

        for old in PACKAGE_MAP:
            if re.search(
                r"(?<![A-Za-z0-9_.-])"
                + re.escape(old)
                + r"(?![A-Za-z0-9_.-])",
                content,
            ):
                fail(f"Unmigrated reference: {relative}: {old}")

    log("Old package references check PASS")


def verify_source_unchanged(expected):
    for relative in EXPECTED_FILES:
        source_bytes = (SOURCE / relative).read_bytes()
        expected_bytes = expected[relative]
        target_bytes = (TARGET / relative).read_bytes()

        if target_bytes != expected_bytes:
            fail(f"Target differs from expected content: {relative}")

        if source_bytes == expected_bytes and target_bytes != source_bytes:
            fail(f"Unmodified upstream file changed: {relative}")

    log("Unmodified upstream files PASS")


def update_lockfile():
    command = ["pnpm", "install", "--lockfile-only"]
    log("$ " + " ".join(command))

    result = subprocess.run(command, cwd=ROOT)

    if result.returncode != 0:
        fail(f"pnpm install --lockfile-only failed ({result.returncode})")

    log("pnpm install --lockfile-only PASS")


def verify_lockfile():
    lockfile = ROOT / "pnpm-lock.yaml"

    if not lockfile.is_file():
        fail("pnpm-lock.yaml not found")

    content = lockfile.read_text(encoding="utf-8")

    if "packages/docs-astro:" not in content:
        fail("packages/docs-astro importer missing from lockfile")

    log("docs-astro lockfile importer PASS")


def main():
    log("=" * 72)
    log("Migration: @fumadocs/astro -> docs-astro")
    log(f"Repository: {ROOT}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 72)

    if not SOURCE.is_dir():
        fail(f"Upstream source directory not found: {SOURCE}")

    log("[1/6] Checking upstream inventory")

    actual = inventory(SOURCE)
    expected_names = sorted(EXPECTED_FILES)

    if actual != expected_names:
        missing = sorted(set(expected_names) - set(actual))
        extra = sorted(set(actual) - set(expected_names))
        fail(f"Upstream inventory mismatch. Missing={missing}; Extra={extra}")

    log(f"Upstream inventory PASS ({len(actual)} files)")

    log("[2/6] Preparing expected package contents")
    expected = prepare_expected()
    log(f"Expected package contents prepared ({len(expected)} files)")

    log("[3/6] Preparing target package")
    prepare_target(expected)

    log("[4/6] Applying migration")
    apply_migration(expected)

    log("[5/6] Verifying migration")
    verify_inventory(expected)
    verify_manifest()
    verify_tsconfig()
    verify_old_references()
    verify_source_unchanged(expected)

    log("[6/6] Updating pnpm lockfile")
    update_lockfile()
    verify_lockfile()

    log("=" * 72)
    log("SUCCESS: @fumadocs/astro -> docs-astro")
    log("=" * 72)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        log(f"UNEXPECTED ERROR: {exc}")
        sys.exit(1)
