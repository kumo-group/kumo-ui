
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/ui"
TARGET = ROOT / "packages/docs-ui"
LOG = ROOT / "1.txt"

CORE_FILES = [
    "src/mdx.tsx",
    "src/mdx.server.tsx",
    "src/i18n.tsx",
    "src/provider/next.tsx",
    "src/provider/astro.tsx",
    "src/provider/react-router.tsx",
    "src/provider/tanstack.tsx",
    "src/provider/waku.tsx",
    "src/layouts/shared/index.tsx",
    "src/layouts/docs/index.tsx",
    "src/layouts/flux/index.tsx",
    "src/layouts/glass/index.tsx",
    "src/layouts/notebook/index.tsx",
    "src/layouts/spacious/index.tsx",
    "src/components/card.tsx",
    "src/components/codeblock.rsc.tsx",
    "src/components/dynamic-codeblock.core.tsx",
    "src/components/dynamic-codeblock.tsx",
    "src/components/image-zoom.tsx",
    "src/components/inline-toc.tsx",
    "src/components/dialog/search-algolia.tsx",
    "src/components/dialog/search-default.tsx",
    "src/components/dialog/search-orama.tsx",
    "src/components/dialog/search.tsx",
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
    "src/layouts/shared/client.tsx",
    "src/layouts/shared/page-actions.tsx",
    "src/layouts/docs/client.tsx",
    "src/layouts/docs/page/index.tsx",
    "src/layouts/flux/page/index.tsx",
    "src/layouts/glass/page/index.tsx",
    "src/layouts/home/navbar.tsx",
    "src/layouts/home/not-found.tsx",
    "src/layouts/notebook/client.tsx",
    "src/layouts/notebook/page/index.tsx",
    "src/layouts/spacious/page/index.tsx",
    "src/layouts/docs/page/slots/breadcrumb.tsx",
    "src/layouts/docs/page/slots/footer.tsx",
    "src/layouts/flux/slots/tab-dropdown.tsx",
    "src/layouts/flux/page/slots/breadcrumb.tsx",
    "src/layouts/flux/page/slots/footer.tsx",
    "src/layouts/glass/slots/sidebar.tsx",
    "src/layouts/glass/page/slots/breadcrumb.tsx",
    "src/layouts/glass/page/slots/footer.tsx",
    "src/layouts/glass/page/slots/toc.tsx",
    "src/layouts/home/slots/header.tsx",
    "src/layouts/notebook/slots/header.tsx",
    "src/layouts/notebook/page/slots/breadcrumb.tsx",
    "src/layouts/notebook/page/slots/footer.tsx",
    "src/layouts/spacious/slots/actions.tsx",
    "src/utils/use-footer-items.ts",
    "test/ai-chat.test.tsx",
    "test/codeblock.test.tsx",
    "test/i18n.test.tsx",
    "test/search-dialog.test.tsx",
    "test/sidebar.test.tsx",
]

# These are package-name references in diagnostic strings, not API names.
UI_DIAGNOSTIC_FILES = [
    "src/components/dialog/search.tsx",
    "src/layouts/flux/index.tsx",
    "src/layouts/glass/index.tsx",
    "src/layouts/home/index.tsx",
    "src/layouts/docs/client.tsx",
    "src/layouts/docs/page/index.tsx",
    "src/layouts/flux/page/index.tsx",
    "src/layouts/glass/page/index.tsx",
    "src/layouts/notebook/client.tsx",
    "src/layouts/notebook/page/index.tsx",
    "src/layouts/spacious/index.tsx",
    "src/layouts/spacious/page/index.tsx",
]

def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def fail(message: str) -> None:
    log("[ERROR] " + message)
    raise RuntimeError(message)

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def file_map(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): sha256(p)
        for p in root.rglob("*")
        if p.is_file()
    }

def replace_exact(relative: str, old: str, new: str) -> None:
    path = TARGET / relative
    if not path.is_file():
        fail(f"Expected file missing: {relative}")
    content = path.read_text(encoding="utf-8")
    if old not in content:
        fail(f"Expected text not found in {relative}: {old}")
    path.write_text(content.replace(old, new), encoding="utf-8")

def main() -> None:
    log("")
    log("Migration: fumadocs-ui -> docs-ui")
    log("Started: " + datetime.now().astimezone().isoformat())
    log("Repository: " + str(ROOT))

    if not SOURCE.is_dir():
        fail(f"Upstream package not found: {SOURCE}")
    if TARGET.exists():
        fail(f"Target already exists; refusing to overwrite: {TARGET}")

    source_files = file_map(SOURCE)
    if not source_files:
        fail("Upstream package is empty")

    required = [
        "package.json",
        "tsconfig.json",
        "README.md",
        "tsdown.config.ts",
        "vitest.config.ts",
        "registry/index.ts",
        "src/mdx.tsx",
        "src/mdx.server.tsx",
        "css/style.css",
    ]
    for name in required:
        if name not in source_files:
            fail(f"Required upstream file missing: {name}")

    for name in CORE_FILES + UI_DIAGNOSTIC_FILES:
        if name not in source_files:
            fail(f"Allowlisted file missing upstream: {name}")

    log("[1/5] Copying complete upstream package")
    shutil.copytree(SOURCE, TARGET)

    log("[2/5] Updating package identity and workspace dependencies")
    manifest_path = TARGET / "package.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("name") != "fumadocs-ui":
        fail("Unexpected upstream package name")

    manifest["name"] = "docs-ui"

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps = manifest.get(section, {})
        for old, new in (
            ("@fumadocs/tailwind", "docs-tailwind"),
            ("@fumadocs/cli", "docs-cli"),
            ("fumadocs-core", "docs-core"),
            ("tsconfig", "docs-tsconfig"),
        ):
            if old in deps:
                deps[new] = deps.pop(old)

    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    log("[3/5] Updating TypeScript and registry metadata")
    tsconfig_path = TARGET / "tsconfig.json"
    tsconfig = json.loads(tsconfig_path.read_text(encoding="utf-8"))
    if tsconfig.get("extends") != "tsconfig/react-library.json":
        fail("Unexpected tsconfig extends value")
    tsconfig["extends"] = "docs-tsconfig/react-library.json"
    tsconfig_path.write_text(
        json.dumps(tsconfig, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    registry_path = TARGET / "registry/index.ts"
    registry = registry_path.read_text(encoding="utf-8")
    expected_registry = (
        "    'fumadocs-core': null,",
        "    'fumadocs-ui': null,",
    )
    for old in expected_registry:
        if old not in registry:
            fail(f"Registry dependency not found: {old}")
    registry = registry.replace(
        "    'fumadocs-core': null,",
        "    'docs-core': null,",
    )
    registry = registry.replace(
        "    'fumadocs-ui': null,",
        "    'docs-ui': null,",
    )
    registry_path.write_text(registry, encoding="utf-8")

    for relative in CORE_FILES:
        replace_exact(relative, "fumadocs-core/", "docs-core/")

    for relative in UI_DIAGNOSTIC_FILES:
        path = TARGET / relative
        content = path.read_text(encoding="utf-8")
        if "fumadocs-ui/" in content:
            path.write_text(
                content.replace("fumadocs-ui/", "docs-ui/"),
                encoding="utf-8",
            )

    log("[4/5] Verifying package structure and content")
    target_files = file_map(TARGET)
    if set(target_files) != set(source_files):
        missing = sorted(set(source_files) - set(target_files))
        extra = sorted(set(target_files) - set(source_files))
        fail(f"File tree mismatch; missing={missing}, extra={extra}")

    allowed = set(CORE_FILES) | set(UI_DIAGNOSTIC_FILES) | {
        "package.json",
        "tsconfig.json",
        "registry/index.ts",
    }
    for relative, digest in source_files.items():
        if relative not in allowed and target_files[relative] != digest:
            fail(f"Unexpected file modification: {relative}")

    manifest = json.loads((TARGET / "package.json").read_text(encoding="utf-8"))
    if manifest.get("name") != "docs-ui":
        fail("Package identity verification failed")

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps = manifest.get(section, {})
        for name in ("@fumadocs/tailwind", "@fumadocs/cli", "fumadocs-core", "tsconfig"):
            if name in deps:
                fail(f"Old workspace dependency remains: {section}.{name}")

    tsconfig = json.loads((TARGET / "tsconfig.json").read_text(encoding="utf-8"))
    if tsconfig.get("extends") != "docs-tsconfig/react-library.json":
        fail("TypeScript inheritance verification failed")

    registry = (TARGET / "registry/index.ts").read_text(encoding="utf-8")
    if "'docs-core': null" not in registry or "'docs-ui': null" not in registry:
        fail("Registry workspace dependency verification failed")

    for relative in CORE_FILES:
        content = (TARGET / relative).read_text(encoding="utf-8")
        if "fumadocs-core/" in content:
            fail(f"Old core import remains: {relative}")

    for relative in UI_DIAGNOSTIC_FILES:
        content = (TARGET / relative).read_text(encoding="utf-8")
        if "fumadocs-ui/" in content:
            fail(f"Old UI diagnostic path remains: {relative}")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("TypeScript inheritance: PASS")
    log("Registry dependencies: PASS")
    log("Core source and test imports: PASS")
    log("UI diagnostic package paths: PASS")
    log("Complete file tree integrity: PASS")
    log("Unmodified file integrity: PASS")

    log("[5/5] Updating root pnpm lockfile")
    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    for line in result.stdout.splitlines():
        log(line)
    if result.returncode != 0:
        fail("pnpm install --lockfile-only failed")

    log("Migration result: SUCCESS")
    log("Source: fumadocs-dev/packages/ui")
    log("Target: packages/docs-ui")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("Migration result: FAILED")
        log(str(exc))
        sys.exit(1)
