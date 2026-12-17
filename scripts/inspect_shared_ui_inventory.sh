
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SOURCE="shadcn-admin-main/src"
TARGET="packages/ui/src"

python3 <<'PY'
from pathlib import Path

source = Path("shadcn-admin-main/src")
target = Path("packages/ui/src")

excluded = {
    "tasks",
    "users",
}

def inventory(title, source_dir, target_dir, suffixes):
    print()
    print("=" * 72)
    print(title)
    print("=" * 72)

    if not source_dir.exists():
        print(f"Missing source directory: {source_dir}")
        return

    files = sorted(
        p for p in source_dir.rglob("*")
        if p.is_file() and p.suffix in suffixes
    )

    if not files:
        print("(no files)")
        return

    for path in files:
        relative = path.relative_to(source_dir)
        parts = {part.lower() for part in relative.parts}

        if parts & excluded:
            status = "EXCLUDED"
        elif (target_dir / relative).exists():
            status = "MIGRATED"
        else:
            status = "PENDING"

        print(f"[{status:8}] {relative}")

    counts = {
        status: sum(
            1 for p in files
            if (
                "EXCLUDED" if {part.lower() for part in p.relative_to(source_dir).parts} & excluded
                else "MIGRATED" if (target_dir / p.relative_to(source_dir)).exists()
                else "PENDING"
            ) == status
        )
        for status in ("MIGRATED", "PENDING", "EXCLUDED")
    }

    print(
        f"\nTotal: {len(files)} | "
        f"Migrated: {counts['MIGRATED']} | "
        f"Pending: {counts['PENDING']} | "
        f"Excluded: {counts['EXCLUDED']}"
    )

inventory(
    "COMPONENTS",
    source / "components",
    target / "components",
    {".tsx", ".ts"},
)

inventory(
    "HOOKS",
    source / "hooks",
    target / "hooks",
    {".tsx", ".ts"},
)

inventory(
    "LIB",
    source / "lib",
    target / "lib",
    {".tsx", ".ts"},
)
PY
