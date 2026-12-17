#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

python3 <<'PY'
import json
import re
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

# Preflight
for src, dst in files.items():
    src_path = source / src
    dst_path = target / dst

    if not src_path.is_file():
        sys.exit(f"ERROR: source missing: {src_path}")

    if dst_path.exists():
        sys.exit(f"ERROR: refusing to overwrite: {dst_path}")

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
            f"expected {version}."
        )

# Rewrite import aliases.
alias_map = {
    "@/components/ui/button": "./button",
    "@/components/ui/calendar": "./calendar",
    "@/components/ui/popover": "./popover",
    "@/lib/utils": "../lib/utils",
}

outputs = {}

for src, dst in files.items():
    content = (source / src).read_text()

    for old, new in alias_map.items():
        pattern = r"""(?<=from\s)(['"])""" + re.escape(old) + r"""(['"])"""

        content = re.sub(
            pattern,
            lambda m: m.group(1) + new + m.group(2),
            content,
        )

    # Verify no unresolved aliases remain.
    unresolved = []

    for line_number, line in enumerate(content.splitlines(), 1):
        if re.search(r"""from\s+['"]@/""", line):
            unresolved.append(f"{line_number}: {line}")

    if unresolved:
        sys.exit(
            f"ERROR: unresolved alias in {src}:\n"
            + "\n".join(unresolved)
        )

    outputs[target / dst] = content

# Write migrated source files.
for path, content in outputs.items():
    path.write_text(content)
    print(f"[CREATED] {path.relative_to(root)}")

# Update dependencies.
for name, version in new_dependencies.items():
    dependencies[name] = version

package_file.write_text(
    json.dumps(package, ensure_ascii=False, indent=2) + "\n"
)

print("[UPDATED] packages/ui/package.json")
print("[SUCCESS] DatePicker and Calendar migrated.")
PY