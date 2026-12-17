#!/usr/bin/env python3
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "scripts" / "build_registry.py"

content = path.read_text(encoding="utf-8")

old = 'source = ROOT / file.get("path", "")'
new = 'source = REGISTRY_FILE.parent / file.get("path", "")'

if old in content:
    path.write_text(content.replace(old, new), encoding="utf-8")
    print("[OK] Registry source path resolution fixed")
elif new in content:
    print("[OK] Already fixed")
else:
    raise SystemExit("[ERROR] Cannot find source path expression")