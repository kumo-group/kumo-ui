
#!/usr/bin/env python3
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "shadcn-admin-main" / "src"
TARGET = ROOT / "packages" / "ui" / "src"
OUTPUT = ROOT / "1.txt"

GROUPS = {
    "Components": (
        SOURCE / "components" / "ui",
        TARGET / "components",
    ),
    "Hooks": (
        SOURCE / "hooks",
        TARGET / "hooks",
    ),
    "Lib": (
        SOURCE / "lib",
        TARGET / "lib",
    ),
}

SKIP_COMPONENTS = {
    # Application-level components, not shared UI primitives.
    "app-sidebar.tsx",
    "command-menu.tsx",
    "config-drawer.tsx",
}


def source_files(directory):
    if not directory.exists():
        return []
    return sorted(
        p for p in directory.rglob("*")
        if p.is_file() and p.suffix in {".ts", ".tsx"}
    )


def target_exists(source_file, source_root, target_root):
    relative = source_file.relative_to(source_root)
    candidates = [
        target_root / relative,
        target_root / relative.with_suffix(".tsx"),
        target_root / relative.with_suffix(".ts"),
    ]
    return any(p.is_file() for p in candidates)


def imports(path):
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return []

    return re.findall(
        r"""(?:from\s+|import\s*)['"]([^'"]+)['"]""",
        content,
    )


def main():
    lines = []
    lines.append("Kumo UI remaining migration inventory")
    lines.append(f"Source: {SOURCE}")
    lines.append(f"Target: {TARGET}")
    lines.append("")

    if not SOURCE.is_dir() or not TARGET.is_dir():
        print("ERROR: source or target directory does not exist.")
        return 1

    for name, (source_root, target_root) in GROUPS.items():
        files = source_files(source_root)
        pending = []

        for path in files:
            if name == "Components" and path.name in SKIP_COMPONENTS:
                continue
            if not target_exists(path, source_root, target_root):
                pending.append(path)

        lines.append(f"## {name}")
        lines.append(f"Total: {len(files)}")
        lines.append(f"Pending: {len(pending)}")
        lines.append("")

        for path in pending:
            lines.append(f"[PENDING] {path.relative_to(SOURCE)}")
            for item in imports(path):
                lines.append(f"  import: {item}")
            lines.append("")

    result = "\n".join(lines)
    OUTPUT.write_text(result + "\n", encoding="utf-8")
    print(result)
    print(f"\nReport written to: {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
