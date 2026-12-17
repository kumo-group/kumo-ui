
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/create-app"
TARGET = ROOT / "packages/docs-create-app"
LOG = ROOT / "1.txt"

OLD_NAME = "create-fumadocs-app"
NEW_NAME = "docs-create-app"

ALLOWED_CHANGES = {
    "package.json",
    "tsconfig.json",
    "README.md",
    "src/bin.ts",
    "src/plugins/feature.ts",
    "src/constants.ts",
    "scripts/sync.ts",
}

DEPENDENCY_MAPPING = {
    "@fumadocs/cli": "docs-cli",
    "tsconfig": "docs-tsconfig",
}

RELATIVE_PACKAGE_MAPPING = {
    "../../create-app-versions/package.json":
        "../../docs-create-app-versions/package.json",
    "../../core/package.json":
        "../../docs-core/package.json",
    "../../mdx/package.json":
        "../../docs-mdx/package.json",
    "../../ui/package.json":
        "../../docs-ui/package.json",
    "../../astro/package.json":
        "../../docs-astro/package.json",
}


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_exact(content, old, new, expected=1):
    count = content.count(old)
    if count != expected:
        raise RuntimeError(
            f"Expected {expected} occurrence(s), found {count}: {old}"
        )
    return content.replace(old, new, expected)


def transform_manifest(source):
    manifest = json.loads(json.dumps(source))

    if manifest.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected package name: {manifest.get('name')}"
        )

    manifest["name"] = NEW_NAME

    if manifest.get("description") != (
        "Create a new documentation site with Fumadocs"
    ):
        raise RuntimeError("Unexpected package description")

    manifest["description"] = (
        "Create a new documentation site with Kumo Docs"
    )

    for section in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
    ):
        dependencies = manifest.get(section, {})
        for old, new in DEPENDENCY_MAPPING.items():
            if old in dependencies:
                if new in dependencies:
                    raise RuntimeError(
                        f"Both old and new dependencies exist: "
                        f"{section}/{old}"
                    )
                dependencies[new] = dependencies.pop(old)

    return manifest


def transform_tsconfig(source):
    config = json.loads(json.dumps(source))

    if config.get("extends") != "tsconfig/base.json":
        raise RuntimeError(
            f"Unexpected TypeScript inheritance: {config.get('extends')}"
        )

    config["extends"] = "docs-tsconfig/base.json"
    return config


def transform_readme(content):
    content = replace_exact(
        content,
        "# Create Fumadocs App",
        "# Create Kumo Docs App",
    )
    content = replace_exact(
        content,
        "A CLI tool to create new documentation sites with Fumadocs.",
        "A CLI tool to create new documentation sites with Kumo Docs.",
    )
    content = replace_exact(
        content,
        "npx create-fumadocs-app",
        "npx docs-create-app",
    )
    content = replace_exact(
        content,
        "pnpm create fumadocs-app",
        "pnpm create docs-create-app",
    )
    content = replace_exact(
        content,
        "yarn create fumadocs-app",
        "yarn create docs-create-app",
    )
    return content


def transform_bin(content):
    for old in (
        "@fumadocs/cli/features/ai",
        "@fumadocs/cli/features/lint",
        "@fumadocs/cli/features/og",
        "@fumadocs/cli/features/search",
    ):
        content = replace_exact(
            content,
            old,
            old.replace("@fumadocs/cli", "docs-cli"),
        )

    content = replace_exact(
        content,
        "cac('create-fumadocs-app')",
        "cac('docs-create-app')",
    )
    return content


def transform_feature(content):
    for old in (
        "@fumadocs/cli/config",
        "@fumadocs/cli/features",
        "@fumadocs/cli/project",
    ):
        content = replace_exact(
            content,
            old,
            old.replace("@fumadocs/cli", "docs-cli"),
        )
    return content


def transform_constants(content):
    for old, new in RELATIVE_PACKAGE_MAPPING.items():
        content = replace_exact(content, old, new)
    return content


def transform_sync(content):
    return replace_exact(
        content,
        "path.join('../../examples')",
        "path.join('../../fumadocs-dev/examples')",
    )


TEXT_TRANSFORMS = {
    "README.md": transform_readme,
    "src/bin.ts": transform_bin,
    "src/plugins/feature.ts": transform_feature,
    "src/constants.ts": transform_constants,
    "scripts/sync.ts": transform_sync,
}


def migrate():
    if not SOURCE.is_dir():
        raise RuntimeError(f"Source not found: {SOURCE}")

    if TARGET.exists():
        raise RuntimeError(
            f"Target already exists; refusing to overwrite: {TARGET}"
        )

    source_manifest = read_json(SOURCE / "package.json")
    if source_manifest.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected source package name: {source_manifest.get('name')}"
        )

    log("[1/4] Copying complete upstream package")
    shutil.copytree(SOURCE, TARGET)

    log("[2/4] Updating package identity and dependencies")

    manifest = transform_manifest(source_manifest)
    write_json(TARGET / "package.json", manifest)

    log("[3/4] Updating TypeScript, CLI references and package paths")

    tsconfig = transform_tsconfig(read_json(SOURCE / "tsconfig.json"))
    write_json(TARGET / "tsconfig.json", tsconfig)

    for relative, transform in TEXT_TRANSFORMS.items():
        source_path = SOURCE / relative
        target_path = TARGET / relative

        original = source_path.read_text(encoding="utf-8")
        updated = transform(original)
        target_path.write_text(updated, encoding="utf-8")


def verify():
    log("Verifying package structure and content")

    source_files = {
        p.relative_to(SOURCE).as_posix()
        for p in SOURCE.rglob("*")
        if p.is_file()
    }
    target_files = {
        p.relative_to(TARGET).as_posix()
        for p in TARGET.rglob("*")
        if p.is_file()
    }

    if source_files != target_files:
        raise RuntimeError(
            "File structure mismatch: "
            f"missing={sorted(source_files - target_files)}, "
            f"extra={sorted(target_files - source_files)}"
        )

    for relative in sorted(source_files - ALLOWED_CHANGES):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(f"File content mismatch: {relative}")

    expected_manifest = transform_manifest(
        read_json(SOURCE / "package.json")
    )
    actual_manifest = read_json(TARGET / "package.json")

    if actual_manifest != expected_manifest:
        raise RuntimeError("Package manifest differs beyond approved changes")

    expected_tsconfig = transform_tsconfig(
        read_json(SOURCE / "tsconfig.json")
    )
    actual_tsconfig = read_json(TARGET / "tsconfig.json")

    if actual_tsconfig != expected_tsconfig:
        raise RuntimeError("TypeScript configuration mismatch")

    for relative, transform in TEXT_TRANSFORMS.items():
        expected = transform(
            (SOURCE / relative).read_text(encoding="utf-8")
        )
        actual = (TARGET / relative).read_text(encoding="utf-8")

        if actual != expected:
            raise RuntimeError(
                f"File differs beyond approved transformation: {relative}"
            )

    required_files = (
        "src/bin.ts",
        "src/index.ts",
        "src/constants.ts",
        "src/auto-install.ts",
        "src/plugins/feature.ts",
        "scripts/sync.ts",
        "tsdown.config.ts",
        "vitest.config.ts",
        "template",
    )

    for entry in required_files:
        if not (TARGET / entry).exists():
            raise RuntimeError(f"Expected package entry missing: {entry}")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("CLI package references: PASS")
    log("Relative package metadata paths: PASS")
    log("Template synchronization path: PASS")
    log("README commands: PASS")
    log("Build and test configuration: PASS")
    log("Complete source file integrity: PASS")


def main():
    log()
    log("Migration: create-fumadocs-app -> docs-create-app")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    migrate()
    verify()

    log("[4/4] Updating root pnpm lockfile")
    run_command = ["pnpm", "install", "--lockfile-only"]
    log("$ " + " ".join(run_command))

    result = subprocess.run(
        run_command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.stdout:
        for line in result.stdout.rstrip().splitlines():
            log(line)

    if result.returncode:
        raise RuntimeError("pnpm install --lockfile-only failed")

    log("Migration result: SUCCESS")
    log(f"Source: {SOURCE.relative_to(ROOT)}")
    log(f"Target: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
