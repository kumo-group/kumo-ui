
from pathlib import Path
from datetime import datetime
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "fumadocs-dev/packages/openapi-standalone"
TARGET = ROOT / "packages/docs-openapi-standalone"
LOG = ROOT / "1.txt"
LOCKFILE = ROOT / "pnpm-lock.yaml"

EXPECTED_FILES = {
    "CHANGELOG.md",
    "package.json",
    "src/app/client.tsx",
    "src/app/index.tsx",
    "src/app/search.tsx",
    "src/app/styles.css",
    "src/app/types.ts",
    "src/build.ts",
    "src/cli.ts",
    "src/hono.ts",
    "src/index.ts",
    "src/render.tsx",
    "src/worker.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vite.config.ts",
}

PACKAGE_MAP = {
    "@fumadocs/openapi-standalone": "docs-openapi-standalone",
    "@fumadocs/tailwind": "docs-tailwind",
    "@fumadocs/satteri": "docs-satteri",
    "fumadocs-core": "docs-core",
    "fumadocs-openapi": "docs-openapi",
    "fumadocs-ui": "docs-ui",
    "tsconfig": "docs-tsconfig",
}

TEXT_EXTENSIONS = {
    ".md", ".mdx", ".json", ".ts", ".tsx", ".js",
    ".jsx", ".mjs", ".cjs", ".css", ".scss",
    ".yaml", ".yml",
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
    result = {}
    for relative in EXPECTED_FILES:
        path = SOURCE / relative
        result[relative] = sha256(path.read_bytes())
    return result


def replace_package_references(text):
    return PACKAGE_PATTERN.sub(
        lambda match: PACKAGE_MAP[match.group(0)],
        text,
    )


def prepare_expected():
    expected = {}

    for relative in sorted(EXPECTED_FILES):
        source_path = SOURCE / relative
        raw = source_path.read_bytes()

        if source_path.suffix.lower() in TEXT_EXTENSIONS:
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
                count = len(re.findall(
                    re.escape(old),
                    original,
                ))
                if count:
                    counts[old] = count

            if counts:
                log(f"  {relative}: {counts}")
        else:
            expected[relative] = raw

    return expected


def check_target_safety(expected):
    if not TARGET.exists():
        return

    actual = inventory(TARGET)
    expected_names = set(expected)

    if actual != expected_names:
        missing = sorted(expected_names - actual)
        extra = sorted(actual - expected_names)
        raise RuntimeError(
            "Existing target inventory differs from expected.\n"
            f"Missing: {missing}\n"
            f"Extra: {extra}"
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
    expected_names = set(expected)

    if actual != expected_names:
        raise RuntimeError(
            f"Target inventory mismatch: "
            f"missing={sorted(expected_names - actual)}, "
            f"extra={sorted(actual - expected_names)}"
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

    if manifest.get("name") != "docs-openapi-standalone":
        raise RuntimeError(
            f"Incorrect package name: {manifest.get('name')}"
        )

    for section_name in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        dependencies = manifest.get(section_name, {})
        if not isinstance(dependencies, dict):
            continue

        for old, new in PACKAGE_MAP.items():
            if old in dependencies:
                raise RuntimeError(
                    f"Old dependency remains: {section_name}.{old}"
                )

        for new in PACKAGE_MAP.values():
            if new in dependencies:
                original_name = next(
                    old for old, migrated in PACKAGE_MAP.items()
                    if migrated == new
                )
                source_manifest = load_json(SOURCE / "package.json")
                source_section = source_manifest.get(section_name, {})
                if original_name in source_section:
                    expected_version = source_section[original_name]
                    if dependencies[new] != expected_version:
                        raise RuntimeError(
                            f"Dependency version mismatch: "
                            f"{section_name}.{new}: "
                            f"{dependencies[new]} != {expected_version}"
                        )

    expected_dependencies = {
        "hono": "^4.13.23",
    }
    for name, version in expected_dependencies.items():
        if manifest.get("dependencies", {}).get(name) != version:
            raise RuntimeError(f"External dependency changed: {name}")

    log("Package identity and dependency metadata PASS")


def verify_tsconfig():
    config = load_json(TARGET / "tsconfig.json")

    if config.get("extends") != "docs-tsconfig/react-library.json":
        raise RuntimeError(
            f"Unexpected tsconfig extends: {config.get('extends')}"
        )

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

    if "packages/docs-openapi-standalone:" not in lock_content:
        raise RuntimeError(
            "docs-openapi-standalone lockfile importer not found"
        )

    log("docs-openapi-standalone lockfile importer PASS")


def main():
    LOG.write_text("", encoding="utf-8")

    log("=" * 80)
    log("Migration: @fumadocs/openapi-standalone -> docs-openapi-standalone")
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

        if not TARGET.exists():
            TARGET.mkdir(parents=True)
            log("Created target directory")

        section("[4/6] Applying migration")
        apply_migration(expected)

        section("[5/6] Verifying migration")
        verify_inventory(expected)
        verify_manifest()
        verify_tsconfig()
        verify_old_references()
        verify_upstream_unchanged(snapshot)

        section("[6/6] Updating pnpm lockfile")
        update_lockfile()

        section("MIGRATION SUCCESS")
        log("SUCCESS: @fumadocs/openapi-standalone -> docs-openapi-standalone")
        return 0

    except Exception as exc:
        section("MIGRATION FAILED")
        log(str(exc))
        log("No further migration steps were executed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
