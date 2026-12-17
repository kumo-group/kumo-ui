#!/usr/bin/env python3

from pathlib import Path

root = Path(__file__).resolve().parent.parent
file = root / "packages/ui/src/components/calendar.tsx"

if not file.is_file():
    raise SystemExit(f"ERROR: file not found: {file}")

content = file.read_text(encoding="utf-8")

old = "ref={rootRef}"
new = "ref={rootRef as React.Ref<HTMLDivElement>}"

if new in content:
    print("[SKIP] Calendar ref already fixed.")
elif old not in content:
    raise SystemExit("ERROR: expected ref={rootRef} not found.")
else:
    content = content.replace(old, new, 1)
    file.write_text(content, encoding="utf-8")
    print("[UPDATED] calendar.tsx")

print("[SUCCESS]")