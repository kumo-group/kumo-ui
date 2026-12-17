#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

python3 <<'PY'
import json
import sys
from pathlib import Path

root = Path.cwd()
source = root / "shadcn-admin-main/src/components"
target = root / "packages/ui/src/components"
package_file = root / "packages/ui/package.json"

files = {
    "ui/calendar.tsx": "calendar.tsx",
    "date-picker.tsx": "date-picker.tsx",
}

# Preflight: check all source files and prevent overwriting.
for src, dst in files.items():
    src_path = source / src
    dst_path = target / dst

    if not src_path.is_file():
        sys.exit(f"ERROR: source missing: {src_path}")

    if dst_path.exists():
        sys.exit(f"ERROR: refusing to overwrite: {dst_path}")

# Required migrated components.
for name in ("button.tsx", "popover.tsx"):
    if not (target / name).is_file():
        sys.exit(f"ERROR: required component missing: {name}")

package = json.loads(package_file.read_text())
dependencies = package.setdefault("dependencies", {})

new_dependencies = {
    "date-fns": "^4.1.0",
    "react-day-picker": "9.14.0",
}

for name, version in new_dependencies.items():
    current = dependencies.get(name)
    if current and current != version:
        sys.exit(
            f"ERROR: {name} already has version {current}; "
            f"expected {version}. Resolve before migration."
        )

outputs = {}

for src, dst in files.items():
    content = (source / src).read_text()

    # Internal utility imports.
    content = content.replace(
        "'@/lib/utils'", "'../lib/utils'"
    ).replace(
        '"@/lib/utils"', '"../lib/utils"'
    )

    # Button imports.
    content = content.replace(
        "'@/components/ui/button'", "'./button'"
    ).replace(
        '"@/components/ui/button"', '"./button"'
    )

    # Popover imports.
    content = content.replace(
        "'@/components/ui/popover'", "'./popover'"
    ).replace(
        '"@/components/ui/popover"', '"./popover"'
    )

    # Calendar imports.
    content = content.replace(
        "'@/components/ui/calendar'", "'./calendar'"
    ).replace(
        '"@/components/ui/calendar"', '"./calendar"'
    )

    # Reject any remaining unresolved aliases.
    if "@/components/" in content or "@/lib/" in content:
        remaining = [
            line for line in content.splitlines()
            if "@/components/" in line or "@/lib/" in line
        ]
        sys.exit(
            f"ERROR: unresolved alias in {src}:\n"
            + "\n".join(remaining)
        )

    outputs[target / dst] = content

# Write files only after all checks pass.
for path, content in outputs.items():
    path.write_text(content)
    print(f"[CREATED] {path.relative_to(root)}")

for name, version in new_dependencies.items():
    dependencies[name] = version

package_file.write_text(
    json.dumps(package, ensure_ascii=False, indent=2) + "\n"
)

print("[UPDATED] packages/ui/package.json")
print("[SUCCESS] DatePicker and Calendar migrated.")
PY