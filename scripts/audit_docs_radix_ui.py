from pathlib import Path
from datetime import datetime
import hashlib
import json
import sys


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/radix-ui"
TARGET = ROOT / "packages/docs-radix-ui"
LOG = ROOT / "1.txt"

EXPECTED_FILES = 130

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

# 上游包中没有实际 UI 自引用，不执行 UI 自引用替换检查。
UI_FILES = []

TAILWIND_FILES = [
    "src/tailwind/typography.ts",
]

METADATA_FILES = {
    "package.json",
    "tsconfig.json",
    "README.md",
    "registry/index.ts",
}

# 仅允许这些文件发生迁移相关修改。
ALLOWLIST = (
    set(CORE_FILES)
    | set(UI_FILES)
    | set(TAILWIND_FILES)
    | METADATA_FILES
    | {
        "src/layouts/home/index.tsx",
        "src/layouts/notebook/client.tsx",
    }
)


def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def file_inventory(directory: Path) -> dict[str, Path]:
    result = {}

    for path in directory.rglob("*"):
        if not path.is_file():
            continue

        relative = path.relative_to(directory)

        if "node_modules" in relative.parts or ".git" in relative.parts:
            continue

        result[relative.as_posix()] = path

    return result


def sha256(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def check(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)

    log(f"PASS: {message}")


def check_package_json() -> None:
    package = json.loads(read_text(TARGET / "package.json"))

    check(
        package.get("name") == "docs-radix-ui",
        "Package name is docs-radix-ui",
    )

    dependencies = package.get("dependencies", {})
    dev_dependencies = package.get("devDependencies", {})
    peer_dependencies = package.get("peerDependencies", {})

    checks = [
        (
            "docs-tailwind" in dependencies
            and "@fumadocs/tailwind" not in dependencies,
            "Dependency @fumadocs/tailwind -> docs-tailwind",
        ),
        (
            "docs-cli" in dev_dependencies
            and "@fumadocs/cli" not in dev_dependencies,
            "Dev dependency @fumadocs/cli -> docs-cli",
        ),
        (
            "docs-core" in dev_dependencies
            and "fumadocs-core" not in dev_dependencies,
            "Dev dependency fumadocs-core -> docs-core",
        ),
        (
            "docs-tsconfig" in dev_dependencies
            and "tsconfig" not in dev_dependencies,
            "Dev dependency tsconfig -> docs-tsconfig",
        ),
        (
            "docs-core" in peer_dependencies
            and "fumadocs-core" not in peer_dependencies,
            "Peer dependency fumadocs-core -> docs-core",
        ),
    ]

    for condition, message in checks:
        check(condition, message)


def check_tsconfig() -> None:
    config = json.loads(read_text(TARGET / "tsconfig.json"))

    check(
        config.get("extends") == "docs-tsconfig/react-library.json",
        "TypeScript inheritance points to docs-tsconfig",
    )


def check_readme() -> None:
    content = read_text(TARGET / "README.md")

    check(
        '"fumadocs-ui": "npm:docs-radix-ui"' in content,
        "README npm alias points to docs-radix-ui",
    )

    check(
        "npm:@fumadocs/radix-ui" not in content,
        "README has no old npm alias",
    )


def check_registry() -> None:
    content = read_text(TARGET / "registry/index.ts")

    required = [
        "name: 'docs/radix-ui'",
        "'docs-core': null",
        "'docs-radix-ui': null",
        "'fumadocs-ui': 'npm:docs-radix-ui'",
    ]

    for item in required:
        check(
            content.count(item) == 1,
            f"Registry contains exactly one: {item}",
        )

    forbidden = [
        "fumadocs/radix-ui",
        "'fumadocs-core': null",
        "'@fumadocs/radix-ui': null",
        "npm:@docs/radix-ui",
        "npm:@fumadocs/radix-ui",
    ]

    for item in forbidden:
        check(
            item not in content,
            f"Registry excludes old reference: {item}",
        )


def check_references(
    files: list[str],
    old: str,
    new: str,
    label: str,
) -> None:
    for relative in files:
        path = TARGET / relative

        check(
            path.is_file(),
            f"{label}: file exists: {relative}",
        )

        content = read_text(path)

        check(
            old not in content,
            f"{label}: old reference absent: {relative}",
        )

        check(
            new in content,
            f"{label}: new reference present: {relative}",
        )


def check_error_message_migrations() -> None:
    expected = {
        "src/layouts/home/index.tsx": (
            "docs-ui/layouts/home",
        ),
        "src/layouts/notebook/client.tsx": (
            "docs-ui/layouts/notebook",
        ),
    }

    for relative, required in expected.items():
        path = TARGET / relative
        content = read_text(path)

        check(
            "fumadocs-ui/" not in content,
            f"UI error message has no old reference: {relative}",
        )

        for item in required:
            check(
                item in content,
                f"UI error message migrated: {relative}",
            )


def main() -> int:
    LOG.write_text("", encoding="utf-8")

    log("=" * 68)
    log("Audit: @fumadocs/radix-ui -> docs-radix-ui")
    log(f"Started: {datetime.now().isoformat()}")
    log(f"Repository: {ROOT}")
    log("=" * 68)

    check(SOURCE.is_dir(), f"Source directory exists: {SOURCE}")
    check(TARGET.is_dir(), f"Target directory exists: {TARGET}")

    log("")
    log("[1/6] Comparing complete file inventories")

    source_files = file_inventory(SOURCE)
    target_files = file_inventory(TARGET)

    source_names = set(source_files)
    target_names = set(target_files)

    missing = sorted(source_names - target_names)
    extra = sorted(target_names - source_names)

    check(not missing, f"No missing files (source={len(source_names)})")
    check(not extra, f"No extra files (target={len(target_names)})")
    check(len(source_names) == EXPECTED_FILES, f"Source file count is {EXPECTED_FILES}")
    check(len(target_names) == EXPECTED_FILES, f"Target file count is {EXPECTED_FILES}")

    log("")
    log("[2/6] Checking unmodified file integrity")

    check(
        ALLOWLIST.issubset(source_names),
        "All allowlisted files exist in source inventory",
    )
    check(
        ALLOWLIST.issubset(target_names),
        "All allowlisted files exist in target inventory",
    )

    unapproved = sorted(source_names - ALLOWLIST)
    changed = []

    for relative in unapproved:
        if sha256(source_files[relative]) != sha256(target_files[relative]):
            changed.append(relative)

    if changed:
        for relative in changed:
            log(f"UNEXPECTED CHANGE: {relative}")

    check(
        not changed,
        f"All {len(unapproved)} non-allowlisted files are byte-identical",
    )

    log("")
    log("[3/6] Checking package metadata")
    check_package_json()

    log("")
    log("[4/6] Checking TypeScript, README and registry")
    check_tsconfig()
    check_readme()
    check_registry()

    log("")
    log("[5/6] Checking migrated source references")

    check_references(
        CORE_FILES,
        "fumadocs-core",
        "docs-core",
        "Core reference",
    )

    check_references(
        TAILWIND_FILES,
        "@fumadocs/tailwind",
        "docs-tailwind",
        "Tailwind reference",
    )

    check_error_message_migrations()

    log("")
    log("[6/6] Final audit summary")

    log(f"Source files: {len(source_names)}")
    log(f"Target files: {len(target_names)}")
    log(f"Allowlisted files: {len(ALLOWLIST)}")
    log(f"Unmodified files checked: {len(unapproved)}")

    log("File tree integrity: PASS")
    log("Unmodified file integrity: PASS")
    log("Package metadata: PASS")
    log("Registry: PASS")
    log("Reference migration: PASS")
    log("Audit result: SUCCESS")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        log(f"[ERROR] {exc}")
        log("Audit result: FAILED")
        sys.exit(1)