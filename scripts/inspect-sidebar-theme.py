#!/usr/bin/env python3
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

FILES = [
    ROOT / "packages/ui/src/components/sidebar.tsx",
    ROOT / "packages/theme/src/theme.css",
]

PATTERNS = [
    r"--sidebar-[\w-]+",
    r"\bbg-sidebar[\w/-]*",
    r"\btext-sidebar[\w/-]*",
    r"\bborder-sidebar[\w/-]*",
    r"\bring-sidebar[\w/-]*",
]

def main():
    for path in FILES:
        print(f"\n=== {path.relative_to(ROOT)} ===")

        if not path.is_file():
            print("FILE NOT FOUND")
            continue

        lines = path.read_text(encoding="utf-8").splitlines()

        matched = set()

        for i, line in enumerate(lines, 1):
            if any(re.search(pattern, line) for pattern in PATTERNS):
                matched.add(i)

        for i in sorted(matched):
            print(f"{i:4}: {lines[i - 1]}")

if __name__ == "__main__":
    main()