#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

targets = [
    ROOT / "packages/ui/tsconfig.json",
    ROOT / "packages/ui/tsconfig.build.json",
    ROOT / "packages/ui/src/styles/build.ts",
]

for path in targets:
    print(f"\n===== {path.relative_to(ROOT)} =====")
    if path.is_file():
        print(path.read_text(encoding="utf-8"))
    else:
        print("NOT FOUND")

print("\n===== CSS declarations =====")

for base in [ROOT / "packages/ui", ROOT / "apps/web"]:
    if not base.exists():
        continue

    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue

        if path.suffix not in {".d.ts", ".ts"}:
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        if "*.css" in content or "declare module '*.css'" in content:
            print(f"\n--- {path.relative_to(ROOT)} ---")
            print(content)