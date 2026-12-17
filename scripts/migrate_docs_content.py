from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/content"
TARGET = ROOT / "packages/docs-content"
LOG = ROOT / "1.txt"

PACKAGE_NAME = "docs-content"

FILES = [
    ".oxlintrc.json",
    "CHANGELOG.md",
    "package.json",
    "src/index.ts",
    "src/runtime.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vitest.config.ts",
]

ALLOWLIST = {
    "package.json",
    "tsconfig.json",
    "src/index.ts",
    "src/runtime.ts",
}


class MigrationError(Exception):
    pass


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def inventory(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): sha256(path.read_bytes())
        for path in directory.rglob("*")
        if path.is_file() and not path.is_symlink()
    }


def replace_exact(content: str, old: str, new: str, relative: str) -> str:
    if old in content:
        return content.replace(old, new)

    if new in content:
        return content

    raise MigrationError(
        f"Neither old nor new reference found in {relative}: {old}"
    )


def transform_package(content: str) -> str:
    data = json.loads(content)

    if data.get("name") not in ("@fumadocs/content", PACKAGE_NAME):
        raise MigrationError(
            f"Unexpected package name: {data.get('name')}"
        )

    data["name"] = PACKAGE_NAME

    dependency_maps = {
        "devDependencies": {
            "fumadocs-core": "docs-core",
            "tsconfig": "docs-tsconfig",
        },
        "peerDependencies": {
            "fumadocs-core": "docs-core",
        },
    }

    for section, replacements in dependency_maps.items():
        dependencies = data.get(section, {})

        for old, new in replacements.items():
            if old not in dependencies:
                continue

            old_value = dependencies.pop(old)

            if new in dependencies and dependencies[new] != old_value:
                raise MigrationError(
                    f"Conflicting dependency in {section}: {new}"
                )

            dependencies[new] = old_value

    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def transform_tsconfig(content: str) -> str:
    data = json.loads(content)

    old = "tsconfig/base.json"
    new = "docs-tsconfig/base.json"

    if data.get("extends") == old:
        data["extends"] = new
    elif data.get("extends") != new:
        raise MigrationError(
            f"Unexpected tsconfig extends: {data.get('extends')}"
        )

    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def transform_source(relative: str, content: str) -> str:
    if relative in ("src/index.ts", "src/runtime.ts"):
        content = replace_exact(
            content,
            "fumadocs-core",
            "docs-core",
            relative,
        )

    if relative == "src/index.ts":
        content = replace_exact(
            content,
            "@fumadocs/content/runtime",
            "docs-content/runtime",
            relative,
        )

    return content


def expected_files() -> dict[str, bytes]:
    result = {}

    for relative in FILES:
        source_file = SOURCE / relative

        if not source_file.is_file():
            raise MigrationError(f"Missing upstream file: {relative}")

        original = source_file.read_bytes()

        if relative == "package.json":
            updated = transform_package(original.decode("utf-8"))
        elif relative == "tsconfig.json":
            updated = transform_tsconfig(original.decode("utf-8"))
        elif relative in ("src/index.ts", "src/runtime.ts"):
            updated = transform_source(
                relative,
                original.decode("utf-8"),
            )
        else:
            result[relative] = original
            continue

        result[relative] = updated.encode("utf-8")

    return result


def prepare_target(expected: dict[str, bytes]) -> None:
    if not TARGET.exists():
        TARGET.mkdir(parents=True)

    actual_names = {
        path.relative_to(TARGET).as_posix()
        for path in TARGET.rglob("*")
        if path.is_file() and not path.is_symlink()
    }

    expected_names = set(expected)

    if actual_names - expected_names:
        raise MigrationError(
            "Unexpected target files: "
            + ", ".join(sorted(actual_names - expected_names))
        )

    for relative, expected_content in expected.items():
        target_file = TARGET / relative

        if target_file.exists():
            current = target_file.read_bytes()

            if current == expected_content:
                continue

            if relative not in ALLOWLIST:
                raise MigrationError(
                    f"Refusing to overwrite modified file: {relative}"
                )

            source_content = (SOURCE / relative).read_bytes()

            if current != source_content:
                raise MigrationError(
                    f"Target differs from both source and expected result: "
                    f"{relative}"
                )

        target_file.parent.mkdir(parents=True, exist_ok=True)
        target_file.write_bytes(expected_content)


def verify(expected: dict[str, bytes]) -> None:
    actual_names = {
        path.relative_to(TARGET).as_posix()
        for path in TARGET.rglob("*")
        if path.is_file() and not path.is_symlink()
    }

    if actual_names != set(expected):
        raise MigrationError("Target file inventory verification failed")

    for relative, content in expected.items():
        if (TARGET / relative).read_bytes() != content:
            raise MigrationError(f"Content verification failed: {relative}")

    package = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )

    if package.get("name") != PACKAGE_NAME:
        raise MigrationError("Package name verification failed")

    for section, names in {
        "devDependencies": {"docs-core", "docs-tsconfig"},
        "peerDependencies": {"docs-core"},
    }.items():
        dependencies = package.get(section, {})

        if not names.issubset(dependencies):
            raise MigrationError(
                f"Missing dependencies in {section}: "
                f"{sorted(names - set(dependencies))}"
            )

        if section == "devDependencies" and (
            "fumadocs-core" in dependencies or "tsconfig" in dependencies
        ):
            raise MigrationError(f"Old dependency remains in {section}")

    tsconfig = json.loads(
        (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    )

    if tsconfig.get("extends") != "docs-tsconfig/base.json":
        raise MigrationError("tsconfig verification failed")

    index = (TARGET / "src/index.ts").read_text(encoding="utf-8")
    runtime = (TARGET / "src/runtime.ts").read_text(encoding="utf-8")

    for old in ("fumadocs-core", "@fumadocs/content/runtime"):
        if old in index or old in runtime:
            raise MigrationError(f"Old source reference remains: {old}")

    if "docs-content/runtime" not in index:
        raise MigrationError("Runtime self-reference verification failed")

    if "docs-core" not in index or "docs-core" not in runtime:
        raise MigrationError("Core reference verification failed")


def update_lockfile(lines: list[str]) -> None:
    lines.append("[4/4] Updating pnpm lockfile")

    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    lines.extend(result.stdout.splitlines())

    if result.returncode != 0:
        raise MigrationError("pnpm install --lockfile-only failed")


def main() -> int:
    lines = [
        "Migration: @fumadocs/content -> docs-content",
        f"Started: {datetime.now().astimezone().isoformat()}",
        f"Repository: {ROOT}",
        "",
    ]

    try:
        if not SOURCE.is_dir():
            raise MigrationError(f"Source package missing: {SOURCE}")

        lines.append("[1/4] Preparing expected package contents")

        expected = expected_files()

        if len(expected) != 8:
            raise MigrationError(
                f"Unexpected source file count: {len(expected)}"
            )

        lines.append(f"Upstream files: {len(expected)}")

        lines.append("[2/4] Copying and migrating package")

        prepare_target(expected)

        lines.append("[3/4] Verifying migration")

        verify(expected)

        if inventory(SOURCE) != {
            relative: sha256((SOURCE / relative).read_bytes())
            for relative in FILES
        }:
            raise MigrationError("Upstream source integrity check failed")

        lines.append("File inventory: PASS")
        lines.append("Package metadata: PASS")
        lines.append("TypeScript configuration: PASS")
        lines.append("Core references: PASS")
        lines.append("Runtime self-reference: PASS")
        lines.append("CHANGELOG preserved: PASS")
        lines.append("Upstream source preserved: PASS")

        update_lockfile(lines)

        lines.extend([
            "",
            "Migration result: SUCCESS",
            f"Source: {SOURCE.relative_to(ROOT)}",
            f"Target: {TARGET.relative_to(ROOT)}",
        ])

        return_code = 0

    except Exception as exc:
        lines.append(f"[ERROR] {exc}")
        lines.append("Migration result: FAILED")
        return_code = 1

    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

    return return_code


if __name__ == "__main__":
    sys.exit(main())