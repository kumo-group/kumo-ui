from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/radix-ui"
TARGET = ROOT / "packages/docs-radix-ui"
LOG = ROOT / "1.txt"

PACKAGE_NAME = "docs-radix-ui"

CORE_FILES = [
    "src/components/card.tsx",
    "src/components/codeblock.rsc.tsx",
    "src/components/dialog/search-algolia.tsx",
    "src/components/dialog/search-default.tsx",
    "src/components/dialog/search-orama.tsx",
    "src/components/dialog/search.tsx",
    "src/components/dynamic-codeblock.core.tsx",
    "src/components/dynamic-codeblock.tsx",
    "src/components/image-zoom.tsx",
    "src/components/inline-toc.tsx",
    "src/components/sidebar/base.tsx",
    "src/components/sidebar/link-item.tsx",
    "src/components/sidebar/page-tree.tsx",
    "src/components/sidebar/tabs/dropdown.tsx",
    "src/components/sidebar/tabs/index.tsx",
    "src/components/toc/block.tsx",
    "src/components/toc/clerk.tsx",
    "src/components/toc/default.tsx",
    "src/components/toc/index.tsx",
    "src/components/type-table.tsx",
    "src/contexts/i18n.tsx",
    "src/contexts/tree.tsx",
    "src/i18n.tsx",
    "src/layouts/docs/client.tsx",
    "src/layouts/docs/index.tsx",
    "src/layouts/docs/page/index.tsx",
    "src/layouts/docs/page/slots/breadcrumb.tsx",
    "src/layouts/docs/page/slots/footer.tsx",
    "src/layouts/flux/index.tsx",
    "src/layouts/flux/page/index.tsx",
    "src/layouts/flux/page/slots/breadcrumb.tsx",
    "src/layouts/flux/page/slots/footer.tsx",
    "src/layouts/flux/slots/tab-dropdown.tsx",
    "src/layouts/glass/index.tsx",
    "src/layouts/glass/layout-tabs.tsx",
    "src/layouts/glass/page/index.tsx",
    "src/layouts/glass/page/slots/breadcrumb.tsx",
    "src/layouts/glass/page/slots/footer.tsx",
    "src/layouts/glass/page/slots/toc.tsx",
    "src/layouts/glass/slots/sidebar.tsx",
    "src/layouts/home/navbar.tsx",
    "src/layouts/home/not-found.tsx",
    "src/layouts/home/slots/header.tsx",
    "src/layouts/notebook/index.tsx",
    "src/layouts/notebook/page/index.tsx",
    "src/layouts/notebook/page/slots/breadcrumb.tsx",
    "src/layouts/notebook/page/slots/footer.tsx",
    "src/layouts/notebook/slots/header.tsx",
    "src/layouts/shared/client.tsx",
    "src/layouts/shared/index.tsx",
    "src/layouts/shared/page-actions.tsx",
    "src/mdx.server.tsx",
    "src/mdx.tsx",
    "src/provider/astro.tsx",
    "src/provider/next.tsx",
    "src/provider/react-router.tsx",
    "src/provider/tanstack.tsx",
    "src/provider/waku.tsx",
    "src/utils/use-footer-items.ts",
]

UI_FILES = [
    "src/components/dialog/search.tsx",
    "src/layouts/docs/client.tsx",
    "src/layouts/docs/page/index.tsx",
    "src/layouts/flux/index.tsx",
    "src/layouts/flux/page/index.tsx",
    "src/layouts/glass/index.tsx",
    "src/layouts/glass/page/index.tsx",
    "src/layouts/home/index.tsx",
    "src/layouts/notebook/client.tsx",
    "src/layouts/notebook/page/index.tsx",
]

TAILWIND_FILES = [
    "src/tailwind/typography.ts",
]

APPROVED_FILES = set(
    CORE_FILES
    + UI_FILES
    + TAILWIND_FILES
    + [
        "package.json",
        "README.md",
        "registry/index.ts",
        "tsconfig.json",
    ]
)


class MigrationError(Exception):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(directory: Path) -> dict[str, str]:
    result = {}

    for path in directory.rglob("*"):
        if path.is_file() and not path.is_symlink():
            relative = path.relative_to(directory).as_posix()
            result[relative] = sha256(path)

    return result


def write_log(lines: list[str]) -> None:
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def replace_exact(
    relative: str,
    old: str,
    new: str,
    lines: list[str],
) -> None:
    path = TARGET / relative

    if not path.is_file():
        raise MigrationError(f"Expected file missing: {relative}")

    content = path.read_text(encoding="utf-8")

    if old not in content:
        if new in content:
            lines.append(f"Already migrated: {relative}")
            return

        raise MigrationError(
            f"Neither old nor new reference found: {relative}: {old}"
        )

    updated = content.replace(old, new)

    if updated == content:
        raise MigrationError(f"Replacement produced no change: {relative}")

    path.write_text(updated, encoding="utf-8")
    lines.append(f"Replaced reference: {relative}")


def update_package_json(lines: list[str]) -> None:
    path = TARGET / "package.json"
    data = json.loads(path.read_text(encoding="utf-8"))

    if data.get("name") not in ("@fumadocs/radix-ui", PACKAGE_NAME):
        raise MigrationError(
            f"Unexpected package name: {data.get('name')}"
        )

    data["name"] = PACKAGE_NAME

    dependency_maps = {
        "dependencies": {
            "@fumadocs/tailwind": "docs-tailwind",
        },
        "devDependencies": {
            "@fumadocs/cli": "docs-cli",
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
            if old in dependencies:
                dependencies[new] = dependencies.pop(old)

    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    lines.append("Package identity and dependencies: updated")


def update_tsconfig(lines: list[str]) -> None:
    path = TARGET / "tsconfig.json"
    data = json.loads(path.read_text(encoding="utf-8"))

    expected = "tsconfig/react-library.json"
    replacement = "docs-tsconfig/react-library.json"

    if data.get("extends") == expected:
        data["extends"] = replacement
    elif data.get("extends") != replacement:
        raise MigrationError(
            f"Unexpected tsconfig extends: {data.get('extends')}"
        )

    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    lines.append("TypeScript inheritance: updated")


def update_registry(lines: list[str]) -> None:
    relative = "registry/index.ts"

    replace_exact(
        relative,
        "fumadocs/radix-ui",
        "docs/radix-ui",
        lines,
    )

    replace_exact(
        relative,
        "'fumadocs-core': null",
        "'docs-core': null",
        lines,
    )

    replace_exact(
        relative,
        "'@fumadocs/radix-ui': null",
        "'docs-radix-ui': null",
        lines,
    )

    replace_exact(
        relative,
        "'fumadocs-ui': 'npm:@fumadocs/radix-ui'",
        "'fumadocs-ui': 'npm:docs-radix-ui'",
        lines,
    )


def verify_package(lines: list[str]) -> None:
    data = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )

    if data.get("name") != PACKAGE_NAME:
        raise MigrationError("Package identity verification failed")

    expected = {
        "dependencies": {
            "docs-tailwind",
        },
        "devDependencies": {
            "docs-cli",
            "docs-core",
            "docs-tsconfig",
        },
        "peerDependencies": {
            "docs-core",
        },
    }

    for section, names in expected.items():
        actual = data.get(section, {})
        missing = names - set(actual)

        if missing:
            raise MigrationError(
                f"{section} missing dependencies: {sorted(missing)}"
            )

    lines.append("Package identity: PASS")
    lines.append("Workspace dependencies: PASS")

    tsconfig = json.loads(
        (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    )

    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        raise MigrationError("TypeScript inheritance verification failed")

    lines.append("TypeScript inheritance: PASS")

    registry = (TARGET / "registry/index.ts").read_text(encoding="utf-8")

    for expected_text in (
        "docs/radix-ui",
        "'docs-core': null",
        "'docs-radix-ui': null",
        "'fumadocs-ui': 'npm:docs-radix-ui'",
    ):
        if expected_text not in registry:
            raise MigrationError(
                f"Registry verification failed: {expected_text}"
            )

    lines.append("Registry dependencies: PASS")


def verify_references(lines: list[str]) -> None:
    checks = [
        (CORE_FILES, "fumadocs-core", "docs-core"),
        (UI_FILES, "fumadocs-ui", "docs-ui"),
        (TAILWIND_FILES, "@fumadocs/tailwind", "docs-tailwind"),
    ]

    for files, old, new in checks:
        for relative in files:
            path = TARGET / relative
            content = path.read_text(encoding="utf-8")

            if old in content:
                raise MigrationError(
                    f"Old reference remains in {relative}: {old}"
                )

    lines.append("Allowlisted reference verification: PASS")


def run_lockfile(lines: list[str]) -> None:
    lines.append("[4/5] Updating root pnpm lockfile")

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

    lines.append("Lockfile update: PASS")


def main() -> int:
    lines = [
        "Migration: @fumadocs/radix-ui -> docs-radix-ui",
        f"Started: {datetime.now().astimezone().isoformat()}",
        f"Repository: {ROOT}",
        "",
    ]

    try:
        if not SOURCE.is_dir():
            raise MigrationError(f"Source package missing: {SOURCE}")

        if TARGET.exists():
            raise MigrationError(
                f"Target already exists; refusing to overwrite: {TARGET}"
            )

        source_inventory = inventory(SOURCE)

        if not source_inventory:
            raise MigrationError("Source package is empty")

        lines.append("[1/5] Copying complete upstream package")

        import shutil
        shutil.copytree(SOURCE, TARGET)

        target_inventory = inventory(TARGET)

        if source_inventory != target_inventory:
            raise MigrationError("Initial package copy integrity failed")

        lines.append("Complete source package copied")

        lines.append("[2/5] Updating package identity and dependencies")

        update_package_json(lines)
        update_tsconfig(lines)

        for relative in CORE_FILES:
            replace_exact(relative, "fumadocs-core", "docs-core", lines)

        for relative in UI_FILES:
            replace_exact(relative, "fumadocs-ui", "docs-ui", lines)

        for relative in TAILWIND_FILES:
            replace_exact(
                relative,
                "@fumadocs/tailwind",
                "docs-tailwind",
                lines,
            )

        replace_exact(
            "README.md",
            "npm:@fumadocs/radix-ui",
            "npm:docs-radix-ui",
            lines,
        )

        update_registry(lines)

        lines.append("[3/5] Verifying package metadata")

        verify_package(lines)
        verify_references(lines)

        # Every copied file must remain identical unless explicitly allowlisted.
        lines.append("[4/5] Verifying file integrity")

        final_inventory = inventory(TARGET)

        if set(final_inventory) != set(source_inventory):
            raise MigrationError("Complete file tree integrity failed")

        for relative, original_hash in source_inventory.items():
            if relative in APPROVED_FILES:
                continue

            if final_inventory[relative] != original_hash:
                raise MigrationError(
                    f"Unexpected modification: {relative}"
                )

        lines.append("Complete file tree integrity: PASS")
        lines.append("Unmodified file integrity: PASS")

        # Verify upstream source has not been changed.
        if inventory(SOURCE) != source_inventory:
            raise MigrationError("Upstream source package was modified")

        lines.append("Upstream source integrity: PASS")

        run_lockfile(lines)

        lines.append("")
        lines.append("Migration result: SUCCESS")
        lines.append(f"Source: {SOURCE.relative_to(ROOT)}")
        lines.append(f"Target: {TARGET.relative_to(ROOT)}")
        lines.append("Original upstream package preserved")

        write_log(lines)
        return 0

    except Exception as exc:
        lines.append(f"[ERROR] {exc}")
        lines.append("Migration result: FAILED")
        write_log(lines)
        return 1


if __name__ == "__main__":
    sys.exit(main())