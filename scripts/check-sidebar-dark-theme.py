#!/usr/bin/env python3
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "packages/theme/src/theme.css"
lines = path.read_text(encoding="utf-8").splitlines()

start = next(
    (i for i, line in enumerate(lines) if line.strip() == ".dark {"),
    None,
)

if start is None:
    raise SystemExit("Dark theme block not found")

end = next(
    (i for i in range(start + 1, len(lines)) if lines[i].strip() == "}"),
    len(lines),
)

for i in range(start, end + 1):
    print(f"{i + 1:4}: {lines[i]}")