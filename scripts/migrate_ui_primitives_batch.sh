#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

python3 <<'PY'
import json
import sys
from pathlib import Path

root = Path.cwd()
source = root / "shadcn-admin-main/src/components/ui"
target = root / "packages/ui/src/components"
package_file = root / "packages/ui/package.json"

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

radix_dependencies = {
    "@radix-ui/react-alert-dialog": "^1.1.15",
    "@radix-ui/react-avatar": "^1.1.11",
    "@radix-ui/react-checkbox": "^1.3.3",
    "@radix-ui/react-collapsible": "^1.1.12",
    "@radix-ui/react-radio-group": "^1.3.8",
    "@radix-ui/react-scroll-area": "^1.2.10",
    "@radix-ui/react-switch": "^1.2.6",
    "@radix-ui/react-tabs": "^1.1.13",
}

# Preflight: validate all inputs before making any changes.
if not source.is_dir():
    sys.exit(f"ERROR: source directory missing: {source}")

if not target.is_dir():
    sys.exit(f"ERROR: target directory missing: {target}")

if not package_file.is_file():
    sys.exit(f"ERROR: package.json missing: {package_file}")

missing = [name for name in files if not (source / name).is_file()]
if missing:
    sys.exit("ERROR: missing upstream files: " + ", ".join(missing))

existing = [name for name in files if (target / name).exists()]
if existing:
    sys.exit("ERROR: refusing to overwrite: " + ", ".join(existing))

button_file = target / "button.tsx"
if not button_file.is_file():
    sys.exit("ERROR: migrated button.tsx not found")

button_source = button_file.read_text()
if "buttonVariants" not in button_source:
    sys.exit("ERROR: button.tsx does not expose buttonVariants")

try:
    package = json.loads(package_file.read_text())
except Exception as exc:
    sys.exit(f"ERROR: cannot parse package.json: {exc}")

dependencies = package.setdefault("dependencies", {})
if not isinstance(dependencies, dict):
    sys.exit("ERROR: package.json dependencies must be an object")

# Build all transformed source in memory before writing.
outputs = {}

for name in files:
    content = (source / name).read_text()
    content = content.replace(
        "'@/lib/utils'", "'../lib/utils'"
    ).replace(
        '"@/lib/utils"', '"../lib/utils"'
    )

    if name == "alert-dialog.tsx":
        content = content.replace(
            "'@/components/ui/button'",
            "'./button'"
        ).replace(
            '"@/components/ui/button"',
            '"./button"'
        )

    if name == "collapsible.tsx":
        content = "import * as React from 'react'\n\n" + content

    if name == "skeleton.tsx":
        content = "import * as React from 'react'\n" + content

    if "@/lib/" in content or "@/components/" in content:
        sys.exit(f"ERROR: unresolved alias remains in {name}")

    outputs[target / name] = content

for name, version in radix_dependencies.items():
    current = dependencies.get(name)
    if current is not None and current != version:
        print(f"NOTICE: keeping existing {name} version {current}")
    else:
        dependencies[name] = version

# Write component files and package manifest.
for path, content in outputs.items():
    path.write_text(content)
    print(f"[CREATED] {path.relative_to(root)}")

package_file.write_text(
    json.dumps(package, ensure_ascii=False, indent=2) + "\n"
)
print(f"[UPDATED] {package_file.relative_to(root)}")

print("\nAdded/verified Radix dependencies:")
for name, version in radix_dependencies.items():
    print(f"  {name}: {dependencies[name]}")

print(f"\nMigrated {len(outputs)} components.")
PY
