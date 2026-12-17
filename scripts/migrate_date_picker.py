#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "shadcn-admin-main" / "src" / "components"
TARGET = ROOT / "packages" / "ui" / "src" / "components"
PACKAGE_FILE = ROOT / "packages" / "ui" / "package.json"

FILES = {
    "ui/calendar.tsx": "calendar.tsx",
    "date-picker.tsx": "date-picker.tsx",
}

DEPENDENCIES = {
    "date-fns": "^4.1.0",
    "react-day-picker": "9.14.0",
}

ALIASES = {
    "@/components/ui/button": "./button",
    "@/components/ui/calendar": "./calendar",
    "@/components/ui/popover": "./popover",
    "@/lib/utils": "../lib/utils",
}


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def main():
    print(f"Repository: {ROOT}")

    if not SOURCE.is_dir():
        fail(f"source directory missing: {SOURCE}")

    if not TARGET.is_dir():
        fail(f"target directory missing: {TARGET}")

    if not PACKAGE_FILE.is_file():
        fail(f"package.json missing: {PACKAGE_FILE}")

    # 1. Preflight source and destination.
    for src, dst in FILES.items():
        src_path = SOURCE / src
        dst_path = TARGET / dst

        if not src_path.is_file():
            fail(f"source missing: {src_path}")

        if dst_path.exists():
            fail(f"refusing to overwrite: {dst_path}")

    for name in ("button.tsx", "popover.tsx"):
        if not (TARGET / name).is_file():
            fail(f"required component missing: {name}")

    # 2. Read and validate package.json.
    try:
        package = json.loads(PACKAGE_FILE.read_text())
    except Exception as exc:
        fail(f"cannot read package.json: {exc}")

    dependencies = package.setdefault("dependencies", {})

    for name, version in DEPENDENCIES.items():
        current = dependencies.get(name)

        if current and current != version:
            fail(
                f"{name} version conflict: "
                f"current={current}, expected={version}"
            )

    # 3. Prepare all migrated files in memory.
    outputs = {}

    for src, dst in FILES.items():
        content = (SOURCE / src).read_text()

        for old, new in ALIASES.items():
            content = content.replace(
                f"'{old}'", f"'{new}'"
            ).replace(
                f'"{old}"', f'"{new}"'
            )

        # Verify remaining aliases.
        unresolved = []

        for line_number, line in enumerate(content.splitlines(), 1):
            if re.search(r"""from\s+['"]@/""", line):
                unresolved.append(f"{line_number}: {line}")

        if unresolved:
            fail(
                f"unresolved alias in {src}:\n"
                + "\n".join(unresolved)
            )

        outputs[TARGET / dst] = content

    # 4. Write source files.
    for path, content in outputs.items():
        path.write_text(content)
        print(f"[CREATED] {path.relative_to(ROOT)}")

    # 5. Update dependencies.
    for name, version in DEPENDENCIES.items():
        dependencies[name] = version

    PACKAGE_FILE.write_text(
        json.dumps(package, ensure_ascii=False, indent=2) + "\n"
    )

    print("[UPDATED] packages/ui/package.json")
    print("[SUCCESS] DatePicker and Calendar migrated.")


if __name__ == "__main__":
    main()
