#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "packages/ui/src/styles.d.ts"

DECLARATION = """declare module '*.css' {}
"""

if TARGET.exists():
    content = TARGET.read_text(encoding="utf-8")
    if "declare module '*.css'" in content:
        print("CSS module declaration already exists.")
        raise SystemExit(0)

    TARGET.write_text(
        content.rstrip() + "\n\n" + DECLARATION,
        encoding="utf-8",
    )
else:
    TARGET.write_text(DECLARATION, encoding="utf-8")

print(f"Updated: {TARGET.relative_to(ROOT)}")