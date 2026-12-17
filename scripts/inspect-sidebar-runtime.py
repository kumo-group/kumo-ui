#!/usr/bin/env python3
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "packages/ui/src/components/sidebar.tsx"

PATTERNS = [
    r"SidebarProvider",
    r"defaultOpen",
    r"onOpenChange",
    r"setOpen",
    r"openMobile",
    r"setOpenMobile",
    r"SIDEBAR_COOKIE",
    r"document\.cookie",
    r"addEventListener",
    r"removeEventListener",
    r"key ===",
    r"Sheet",
    r"collapsible",
    r"SidebarMenuButton",
    r"tooltip",
    r"variant",
    r"size",
]

def print_matches(path, patterns, context=5):
    if not path.is_file():
        print(f"\nFILE NOT FOUND: {path.relative_to(ROOT)}")
        return

    lines = path.read_text(encoding="utf-8").splitlines()
    matched = set()

    for i, line in enumerate(lines):
        if any(re.search(pattern, line, re.IGNORECASE) for pattern in patterns):
            matched.update(
                range(max(0, i - context), min(len(lines), i + context + 1))
            )

    print(f"\n=== {path.relative_to(ROOT)} ===")
    previous = -2

    for i in sorted(matched):
        if i > previous + 1:
            print("...")
        print(f"{i + 1:4}: {lines[i]}")
        previous = i

def main():
    print_matches(SOURCE, PATTERNS, context=6)

    print("\n=== Existing Sidebar tests ===")
    roots = [
        ROOT / "packages/ui/src",
        ROOT / "packages/ui",
    ]

    seen = set()
    for base in roots:
        if not base.exists():
            continue

        for path in base.rglob("*"):
            if not path.is_file() or path in seen:
                continue
            seen.add(path)

            if path.suffix not in {".ts", ".tsx", ".js", ".jsx"}:
                continue

            if "node_modules" in path.parts or "dist" in path.parts:
                continue

            if "sidebar" in path.name.lower() and (
                ".test." in path.name
                or ".spec." in path.name
            ):
                print(path.relative_to(ROOT))

    print("\n=== UI package scripts ===")
    package = ROOT / "packages/ui/package.json"
    if package.is_file():
        import json
        data = json.loads(package.read_text(encoding="utf-8"))
        for name, command in data.get("scripts", {}).items():
            print(f"{name}: {command}")

if __name__ == "__main__":
    main()