
from pathlib import Path
from datetime import datetime
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "fumadocs-dev/packages/preview"
TARGET = ROOT / "packages/docs-preview"
LOG = ROOT / "1.txt"
LOCKFILE = ROOT / "pnpm-lock.yaml"

EXPECTED_FILES = {
    ".gitignore",
    "CHANGELOG.md",
    "fumadocs.config.ts",
    "package.json",
    "src/cli/commands.ts",
    "src/cli/index.ts",
    "src/cli/loader.ts",
    "src/components/ai/search.tsx",
    "src/components/hot-reload.tsx",
    "src/components/image.tsx",
    "src/components/logo.tsx",
    "src/components/mermaid.tsx",
    "src/components/provider.tsx",
    "src/config/global.ts",
    "src/config/index.ts",
    "src/config/load-node.ts",
    "src/config/load-runtime.ts",
    "src/constants.ts",
    "src/layouts/config.tsx",
    "src/lib/ai.ts",
    "src/lib/cn.ts",
    "src/lib/env.d.ts",
    "src/lib/env.ts",
    "src/lib/hash.ts",
    "src/lib/md.ts",
    "src/lib/revalidable.ts",
    "src/lib/source/config.ts",
    "src/lib/source/index.ts",
    "src/lib/source/storage.ts",
    "src/lib/source/watcher.ts",
    "src/lib/waku/hot-reload.ts",
    "src/pages/[...slugs].tsx",
    "src/pages/_api/api/chat.ts",
    "src/pages/_api/api/search.ts",
    "src/pages/_api/img.ts",
    "src/pages/_api/og/[...slugs]/image.webp.tsx",
    "src/pages/_root.tsx",
    "src/styles/globals.css",
    "src/waku.server.tsx",
    "tsconfig.json",
    "tsdown.config.ts",
    "waku.config.ts",
}

PACKAGE_MAP = {
    "fumadocs-preview": "docs-preview",
    "@fumadocs/ai-chat": "docs-ai-chat",
    "@fumadocs/vite": "docs-vite",
    "fumadocs-core": "docs-core",
    "fumadocs-ui": "docs-ui",
}

TEXT_EXTENSIONS = {
    ".md", ".mdx", ".json", ".ts", ".tsx", ".js",
    ".jsx", ".mjs", ".cjs", ".css", ".scss",
    ".yaml", ".yml", ".html",
}

PACKAGE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_.-])("
    + "|".join(
        re.escape(name)
        for name in sorted(PACKAGE_MAP, key=len, reverse=True)
    )
    + r")(?![A-Za-z0-9_.-])"
)


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def section(message):
    log()
    log("=" * 80)
    log(message)
    log("=" * 80)


def inventory(directory):
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def source_snapshot():
    return {
        relative: sha256((SOURCE / relative).read_bytes())
        for relative in EXPECTED_FILES
    }


def replace_package_references(content):
    return PACKAGE_PATTERN.sub(
        lambda match: PACKAGE_MAP[match.group(0)],
        content,
    )


def prepare_expected():
    expected = {}

    for relative in sorted(EXPECTED_FILES):
        source_path = SOURCE / relative
        raw = source_path.read_bytes()

        if source_path.suffix.lower() not in TEXT_EXTENSIONS:
            expected[relative] = raw
            continue

        try:
            original = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                f"Cannot decode text file as UTF-8: {relative}: {exc}"
            )

        migrated = replace_package_references(original)
        expected[relative] = migrated.encode("utf-8")

        counts = {}
        for old in PACKAGE_MAP:
            count = len(re.findall(re.escape(old), original))
            if count:
                counts[old] = count

        if counts:
            log(f"  {relative}: {counts}")

    return expected


def check_target_safety(expected):
    if not TARGET.exists():
        log("Target directory does not exist; safe to create")
        return

    actual = inventory(TARGET)
    expected_names = set(expected)

    if actual != expected_names:
        raise RuntimeError(
            "Existing target inventory differs from expected.\n"
            f"Missing: {sorted(expected_names - actual)}\n"
            f"Extra: {sorted(actual - expected_names)}"
        )

    for relative, expected_bytes in expected.items():
        target_path = TARGET / relative
        source_bytes = (SOURCE / relative).read_bytes()
        target_bytes = target_path.read_bytes()

        if target_bytes not in (source_bytes, expected_bytes):
            raise RuntimeError(
                f"Refusing to overwrite modified target file: {relative}"
            )

    log("Existing target inventory and file contents PASS")


def apply_migration(expected):
    TARGET.mkdir(parents=True, exist_ok=True)

    for relative, content in expected.items():
        path = TARGET / relative
        path.parent.mkdir(parents=True, exist_ok=True)

        if not path.exists() or path.read_bytes() != content:
            path.write_bytes(content)

    log("Package files copied and migrated")


def verify_inventory(expected):
    actual = inventory(TARGET)

    if actual != set(expected):
        raise RuntimeError(
            "Target inventory mismatch.\n"
            f"Missing: {sorted(set(expected) - actual)}\n"
            f"Extra: {sorted(actual - set(expected))}"
        )

    for relative, content in expected.items():
        if (TARGET / relative).read_bytes() != content:
            raise RuntimeError(f"Content mismatch: {relative}")

    log(f"File inventory and expected contents PASS ({len(actual)} files)")


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Invalid JSON in {path}: {exc}")


def verify_manifest():
    manifest = load_json(TARGET / "package.json")
    source_manifest = load_json(SOURCE / "package.json")

    if manifest.get("name") != "docs-preview":
        raise RuntimeError(
            f"Incorrect package name: {manifest.get('name')}"
        )

    # CLI executable is part of the package's public interface.
    expected_bin = {
        "docs-preview": "./dist/lib/cli/index.mjs",
    }
    if manifest.get("bin") != expected_bin:
        raise RuntimeError(
            f"Unexpected bin configuration: {manifest.get('bin')}"
        )

    if manifest.get("exports") != source_manifest.get("exports"):
        raise RuntimeError("Package exports unexpectedly changed")

    for section_name in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        source_deps = source_manifest.get(section_name, {})
        migrated_deps = manifest.get(section_name, {})

        if not isinstance(source_deps, dict):
            continue

        expected_deps = {
            PACKAGE_MAP.get(name, name): version
            for name, version in source_deps.items()
        }

        if migrated_deps != expected_deps:
            raise RuntimeError(
                f"{section_name} mismatch.\n"
                f"Expected: {expected_deps}\n"
                f"Actual: {migrated_deps}"
            )

    log("Package identity, CLI bin and dependency metadata PASS")


def verify_config():
    # This package intentionally has no shared tsconfig dependency.
    config = load_json(TARGET / "tsconfig.json")

    if config.get("compilerOptions", {}).get("paths") != {
        "@/*": ["./src/*"]
    }:
        raise RuntimeError("TypeScript path aliases changed unexpectedly")

    if config.get("compilerOptions", {}).get("moduleResolution") != "bundler":
        raise RuntimeError("TypeScript moduleResolution changed unexpectedly")

    log("TypeScript configuration PASS")


def verify_old_references():
    errors = []

    for relative in sorted(EXPECTED_FILES):
        path = TARGET / relative

        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue

        content = path.read_text(encoding="utf-8")

        for old in PACKAGE_MAP:
            if re.search(
                r"(?<![A-Za-z0-9_.-])"
                + re.escape(old)
                + r"(?![A-Za-z0-9_.-])",
                content,
            ):
                errors.append(f"{relative}: {old}")

    if errors:
        raise RuntimeError(
            "Old package references remain:\n" + "\n".join(errors)
        )

    log("Old package references check PASS")


def verify_unmigrated_language_reference():
    # @fumadocs/language belongs to migration item 41.
    # It must not be renamed as part of this package migration.
    changelog = (TARGET / "CHANGELOG.md").read_text(encoding="utf-8")

    if "@fumadocs/language" not in changelog:
        raise RuntimeError(
            "Expected unmigrated @fumadocs/language reference "
            "was unexpectedly changed or removed"
        )

    log("Future package reference @fumadocs/language preserved PASS")


def verify_upstream_unchanged(snapshot):
    for relative, expected_hash in snapshot.items():
        current_hash = sha256((SOURCE / relative).read_bytes())

        if current_hash != expected_hash:
            raise RuntimeError(
                f"Upstream source was modified: {relative}"
            )

    log("Unmodified upstream files PASS")


def update_lockfile():
    if not LOCKFILE.exists():
        raise RuntimeError("pnpm-lock.yaml does not exist")

    log("$ pnpm install --lockfile-only")

    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.stdout:
        for line in result.stdout.splitlines():
            log(line)

    if result.returncode != 0:
        raise RuntimeError(
            f"pnpm install --lockfile-only failed: {result.returncode}"
        )

    log("pnpm install --lockfile-only PASS")

    lock_content = LOCKFILE.read_text(encoding="utf-8")

    if "packages/docs-preview:" not in lock_content:
        raise RuntimeError("docs-preview lockfile importer not found")

    log("docs-preview lockfile importer PASS")


def main():
    LOG.write_text("", encoding="utf-8")

    log("=" * 80)
    log("Migration: fumadocs-preview -> docs-preview")
    log(f"Started: {datetime.now().astimezone().isoformat(timespec='seconds')}")
    log(f"Repository: {ROOT}")
    log(f"Source: {SOURCE}")
    log(f"Target: {TARGET}")
    log("=" * 80)

    try:
        if not SOURCE.is_dir():
            raise RuntimeError(f"Source directory missing: {SOURCE}")

        section("[1/6] Checking upstream inventory")
        actual = inventory(SOURCE)

        if actual != EXPECTED_FILES:
            raise RuntimeError(
                "Upstream inventory mismatch.\n"
                f"Missing: {sorted(EXPECTED_FILES - actual)}\n"
                f"Extra: {sorted(actual - EXPECTED_FILES)}"
            )

        log(f"Upstream inventory PASS ({len(actual)} files)")
        snapshot = source_snapshot()

        section("[2/6] Preparing expected package contents")
        expected = prepare_expected()
        log(f"Expected package contents prepared ({len(expected)} files)")

        section("[3/6] Preparing target package")
        check_target_safety(expected)

        section("[4/6] Applying migration")
        apply_migration(expected)

        section("[5/6] Verifying migration")
        verify_inventory(expected)
        verify_manifest()
        verify_config()
        verify_old_references()
        verify_unmigrated_language_reference()
        verify_upstream_unchanged(snapshot)

        section("[6/6] Updating pnpm lockfile")
        update_lockfile()

        section("MIGRATION SUCCESS")
        log("SUCCESS: fumadocs-preview -> docs-preview")
        return 0

    except Exception as exc:
        section("MIGRATION FAILED")
        log(str(exc))
        log("No further migration steps were executed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
