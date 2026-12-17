from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "fumadocs-dev" / "packages" / "radix-ui"
LOG = ROOT / "1.txt"

KEY_FILES = (
    "package.json",
    "tsconfig.json",
    "README.md",
    "tsdown.config.ts",
    "vitest.config.ts",
    "registry/index.ts",
)

TEXT_SUFFIXES = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".json", ".css", ".scss", ".md", ".mdx", ".yaml", ".yml",
}

REFERENCE_PATTERN = re.compile(
    r"""(?:from\s*|import\s*\(\s*|require\s*\(\s*)['"]([^'"]+)['"]"""
)

NEEDLES = (
    "@fumadocs/radix-ui",
    "fumadocs-ui",
    "fumadocs-core",
    "@fumadocs/tailwind",
    "@fumadocs/cli",
    "tsconfig/",
    "../shared",
    "../../shared",
)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def main() -> int:
    lines: list[str] = []

    def out(value: str = "") -> None:
        lines.append(value)

    out("Inspection: @fumadocs/radix-ui -> docs-radix-ui")
    out(f"Repository: {ROOT}")
    out(f"Source: {SOURCE}")
    out()

    if not SOURCE.is_dir():
        out("[ERROR] Source package directory does not exist.")
        LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines))
        return 1

    # Complete package file inventory.
    files = sorted(
        path for path in SOURCE.rglob("*")
        if path.is_file() and not path.is_symlink()
    )

    out(f"[1] Complete source file inventory ({len(files)} files)")
    for path in files:
        out(path.relative_to(SOURCE).as_posix())
    out()

    # Key metadata and build files.
    out("[2] Key package files")
    for relative in KEY_FILES:
        path = SOURCE / relative
        out()
        out(f"--- {relative} ---")

        if not path.is_file():
            out("[MISSING]")
            continue

        content = read_text(path)

        if relative == "package.json":
            try:
                parsed = json.loads(content)
                out(json.dumps(parsed, ensure_ascii=False, indent=2))
            except json.JSONDecodeError as exc:
                out(f"[INVALID JSON] {exc}")
                out(content)
        else:
            out(content)

    # Actual import specifiers and package-name references.
    out()
    out("[3] Internal and package references")

    reference_count = 0
    for path in files:
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue

        content = read_text(path)
        relative = path.relative_to(SOURCE).as_posix()
        found: set[str] = set()

        for match in REFERENCE_PATTERN.finditer(content):
            specifier = match.group(1)
            if (
                specifier.startswith(".")
                or specifier.startswith("@fumadocs/")
                or specifier.startswith("fumadocs-")
                or specifier == "fumadocs-core"
                or specifier.startswith("tsconfig/")
            ):
                found.add(specifier)

        for needle in NEEDLES:
            if needle in content:
                found.add(f"[text] {needle}")

        if found:
            reference_count += len(found)
            out(f"{relative}:")
            for item in sorted(found):
                out(f"  {item}")

    out(f"Reference entries: {reference_count}")

    # Workspace-level metadata relevant to this source checkout.
    out()
    out("[4] Fumadocs checkout workspace metadata")

    checkout = SOURCE.parent.parent
    for relative in ("package.json", "pnpm-workspace.yaml"):
        path = checkout / relative
        out()
        out(f"--- fumadocs-dev/{relative} ---")
        if path.is_file():
            out(read_text(path))
        else:
            out("[MISSING]")

    out()
    out("Inspection result: COMPLETE")
    out("No source files were modified.")

    result = "\n".join(lines) + "\n"
    LOG.write_text(result, encoding="utf-8")
    print(result, end="")
    print(f"Log written to: {LOG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())