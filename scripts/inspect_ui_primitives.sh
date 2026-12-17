#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOURCE="$ROOT/shadcn-admin-main/src/components/ui"
TARGET="$ROOT/packages/ui/src/components"
UPSTREAM_PACKAGE="$ROOT/shadcn-admin-main/package.json"
TARGET_PACKAGE="$ROOT/packages/ui/package.json"

FILES=(
  alert.tsx
  alert-dialog.tsx
  avatar.tsx
  card.tsx
  checkbox.tsx
  collapsible.tsx
  radio-group.tsx
  scroll-area.tsx
  sheet.tsx
  skeleton.tsx
  switch.tsx
  tabs.tsx
)

cd "$ROOT"

if [[ ! -d "$SOURCE" ]]; then
  echo "ERROR: upstream UI directory not found: $SOURCE"
  exit 1
fi

if [[ ! -f "$UPSTREAM_PACKAGE" || ! -f "$TARGET_PACKAGE" ]]; then
  echo "ERROR: package.json missing"
  exit 1
fi

python3 - "$SOURCE" "$TARGET" "$UPSTREAM_PACKAGE" "$TARGET_PACKAGE" <<'PY'
import json
import re
import sys
from pathlib import Path

source = Path(sys.argv[1])
target = Path(sys.argv[2])
upstream_package = json.loads(Path(sys.argv[3]).read_text())
target_package = json.loads(Path(sys.argv[4]).read_text())

files = [
    "alert.tsx",
    "alert-dialog.tsx",
    "avatar.tsx",
    "card.tsx",
    "checkbox.tsx",
    "collapsible.tsx",
    "radio-group.tsx",
    "scroll-area.tsx",
    "sheet.tsx",
    "skeleton.tsx",
    "switch.tsx",
    "tabs.tsx",
]

upstream_deps = {
    **upstream_package.get("dependencies", {}),
    **upstream_package.get("devDependencies", {}),
}
target_deps = {
    **target_package.get("dependencies", {}),
    **target_package.get("devDependencies", {}),
}

for name in files:
    path = source / name
    print("\n" + "=" * 88)
    print(f"COMPONENT: {name}")
    print("=" * 88)

    if not path.is_file():
        print("[MISSING] upstream source")
        continue

    content = path.read_text()
    destination = target / name
    print(f"TARGET: {'EXISTS' if destination.exists() else 'NOT EXISTS'}")

    imports = re.findall(
        r"""(?:import|export)\s+(?:[\s\S]*?\s+from\s+)?["']([^"']+)["']""",
        content,
    )
    imports += re.findall(
        r"""import\s*\(\s*["']([^"']+)["']\s*\)""",
        content,
    )

    print("\n-- IMPORTS --")
    for item in dict.fromkeys(imports):
        if item.startswith(".") or item.startswith("@/"):
            print(f"  INTERNAL  {item}")
        else:
            version = target_deps.get(item)
            if version is None:
                version = upstream_deps.get(item)
            status = f"target={target_deps.get(item, '-')}, upstream={upstream_deps.get(item, '-')}"
            print(f"  EXTERNAL  {item} ({status})")

    print("\n-- SOURCE --")
    print(content)

print("\n" + "=" * 88)
print("DEPENDENCY COMPARISON")
print("=" * 88)

packages = sorted(set(upstream_deps) | set(target_deps))
for package in packages:
    upstream = upstream_deps.get(package)
    current = target_deps.get(package)
    if upstream != current and (upstream is not None or current is not None):
        print(f"{package}: upstream={upstream or '-'} | target={current or '-'}")
PY
