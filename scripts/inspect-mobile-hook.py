#!/usr/bin/env python3
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "packages/ui/src"

print("=== hooks directory ===")

hooks = SRC / "hooks"

if hooks.exists():
    for path in sorted(hooks.rglob("*")):
        if path.is_file():
            print(path.relative_to(ROOT))
else:
    print("hooks directory not found")

print("\n=== use-mobile references ===")

for path in SRC.rglob("*"):
    if not path.is_file() or path.suffix not in {".ts", ".tsx"}:
        continue

    content = path.read_text(encoding="utf-8")
    if "use-mobile" in content or "useIsMobile" in content:
        print(f"\n--- {path.relative_to(ROOT)} ---")
        for i, line in enumerate(content.splitlines(), 1):
            if "use-mobile" in line or "useIsMobile" in line:
                print(f"{i:4}: {line}")

print("\n=== import resolution ===")

sidebar = SRC / "components/sidebar.tsx"
content = sidebar.read_text(encoding="utf-8")

for match in re.finditer(
    r"""from\s+['"](\.\.?/[^'"]+)['"]""",
    content,
):
    specifier = match.group(1)
    base = (sidebar.parent / specifier).resolve()

    candidates = [
        base.with_suffix(".ts"),
        base.with_suffix(".tsx"),
        base / "index.ts",
        base / "index.tsx",
    ]

    found = [p for p in candidates if p.is_file()]
    print(f"{specifier}:")
    for path in found:
        print(f"  FOUND {path.relative_to(ROOT)}")
    if not found:
        print("  NOT FOUND")