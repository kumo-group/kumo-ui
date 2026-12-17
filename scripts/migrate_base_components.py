
#!/usr/bin/env python3
"""Migrate the first batch of shadcn-admin base UI components into @kumo/ui.

Usage:
    python3 scripts/migrate_base_components.py --check
    python3 scripts/migrate_base_components.py
"""

from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

UPSTREAM = ROOT / "shadcn-admin-main/src/components/ui"
TARGET = ROOT / "packages/ui/src/components"

COMPONENTS = (
    "button.tsx",
    "input.tsx",
    "label.tsx",
    "textarea.tsx",
)


def transform(source: str, filename: str) -> str:
    # Kumo exposes cn through its own shared utility.
    source = source.replace(
        "from '@/lib/utils'",
        'from "../lib/utils"',
    ).replace(
        'from "@/lib/utils"',
        'from "../lib/utils"',
    )

    # Kumo uses the unified radix-ui package instead of individual
    # @radix-ui/react-* packages.
    if filename == "button.tsx":
        source = source.replace(
            "import { Slot } from '@radix-ui/react-slot'",
            'import { Slot } from "radix-ui"',
        )

    if filename == "label.tsx":
        source = source.replace(
            "import * as LabelPrimitive from '@radix-ui/react-label'",
            'import { Label as LabelPrimitive } from "radix-ui"',
        )

    return source.rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="Show planned changes without writing files.",
    )
    args = parser.parse_args()

    missing = [
        path
        for path in (UPSTREAM / name for name in COMPONENTS)
        if not path.is_file()
    ]
    if missing:
        raise SystemExit(
            "Missing upstream components:\n"
            + "\n".join(str(path.relative_to(ROOT)) for path in missing)
        )

    changes: dict[Path, str] = {}

    for filename in COMPONENTS:
        source_path = UPSTREAM / filename
        target_path = TARGET / filename
        source = source_path.read_text(encoding="utf-8")
        changes[target_path] = transform(source, filename)

    print("Base component migration plan:")
    for path, content in changes.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        status = "unchanged" if current == content else (
            "replace" if path.exists() else "create"
        )
        print(f"  [{status}] {path.relative_to(ROOT)}")

    if args.check:
        print("\nCheck only. No files changed.")
        return

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = ROOT / ".migration-backups" / f"base-components-{timestamp}"

    existing = [path for path in changes if path.exists()]
    if existing:
        for path in existing:
            destination = backup_dir / path.relative_to(ROOT)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)
        print(f"\nBackup: {backup_dir.relative_to(ROOT)}")

    for path, content in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    print("\nMigration completed.")


if __name__ == "__main__":
    main()
