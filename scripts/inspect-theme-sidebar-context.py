#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "packages/theme/src/theme.css"

lines = path.read_text(encoding="utf-8").splitlines()

ranges = [
    (1, 45),
    (75, 110),
]

for start, end in ranges:
    print(f"\n=== lines {start}-{end} ===")
    for i in range(start, min(end, len(lines)) + 1):
        print(f"{i:4}: {lines[i - 1]}")

print("\n=== dark theme declarations ===")
for i, line in enumerate(lines, 1):
    if ".dark" in line or "data-theme" in line:
        print(f"{i:4}: {line}")