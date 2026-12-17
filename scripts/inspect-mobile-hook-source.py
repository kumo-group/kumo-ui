#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

files = [
    ROOT / "packages/ui/src/hooks/use-mobile.tsx",
    ROOT / "packages/ui/src/components/sidebar.tsx",
]

for path in files:
    print(f"\n{'=' * 20} {path.relative_to(ROOT)} {'=' * 20}")

    if not path.is_file():
        print("FILE NOT FOUND")
        continue

    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        print(f"{i:4}: {line}")