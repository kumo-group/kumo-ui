#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FILES = [
    "packages/ui/src/hooks/use-mobile.ts",
    "packages/ui/src/components/sheet.tsx",
    "packages/ui/src/components/tooltip.tsx",
    "packages/ui/package.json",
]

for relative in FILES:
    path = ROOT / relative
    print(f"\n{'=' * 20} {relative} {'=' * 20}")

    if not path.exists():
        print("FILE NOT FOUND")
        continue

    lines = path.read_text(encoding="utf-8").splitlines()

    for i, line in enumerate(lines, 1):
        print(f"{i:4}: {line}")