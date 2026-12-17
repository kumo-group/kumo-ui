
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

SCAN_ROOTS = [
    ROOT / "apps" / "web" / "src",
]

KEYWORDS = [
    "useReactTable",
    "getCoreRowModel",
    "getPaginationRowModel",
    "getFilteredRowModel",
    "getSortedRowModel",
    "getHeaderGroups",
    "getVisibleCells",
    "flexRender",
    "getRowModel",
    "getIsSelected",
    "useTableUrlState",
    "DataTableToolbar",
    "DataTablePagination",
    "DataTableBulkActions",
    "DataTableFacetedFilter",
    "DataTableViewOptions",
]

def write(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def run_git(args):
    p = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    write("\n$ git " + " ".join(args))
    write(p.stdout.rstrip())
    if p.returncode:
        raise RuntimeError("Git command failed: " + " ".join(args))

def source_files():
    found = []
    for base in SCAN_ROOTS:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if path.suffix in (".ts", ".tsx"):
                found.append(path)
    return sorted(found)

def inspect_files():
    files = source_files()
    records = []

    for path in files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            continue

        hits = []
        for number, line in enumerate(lines, 1):
            matched = [key for key in KEYWORDS if key in line]
            if matched:
                hits.append((number, line.strip(), matched))

        relative = path.relative_to(ROOT).as_posix()
        name = path.name.lower()
        route_hint = any(
            word in relative.lower()
            for word in ("task", "user", "data-table", "datatable")
        )

        if hits or route_hint:
            records.append((path, lines, hits))

    write("\n===== Table-related source files =====")
    for path, lines, hits in records:
        relative = path.relative_to(ROOT).as_posix()
        write(f"\n--- {relative} ---")
        if not hits:
            write("  No table keyword matches; included by path.")
            continue

        for number, line, matched in hits:
            write(f"{number:4}: {line}")
            write("      [" + ", ".join(matched) + "]")

    return records

def inspect_full_context(records):
    selected = []
    for path, lines, hits in records:
        relative = path.relative_to(ROOT).as_posix().lower()
        if any(word in relative for word in (
            "task", "user", "data-table", "datatable"
        )):
            selected.append((path, lines))

    write("\n===== Relevant file contents =====")
    for path, lines in selected:
        write(f"\n--- {path.relative_to(ROOT)} ({len(lines)} lines) ---")
        for number, line in enumerate(lines, 1):
            write(f"{number:4}: {line}")

def main():
    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            "\n\n===== Step 3 business table inspection "
            + datetime.now().isoformat(timespec="seconds")
            + " =====\n"
        )

    branch = subprocess.check_output(
        ["git", "branch", "--show-current"],
        cwd=ROOT,
        text=True,
    ).strip()

    write(f"Repository: {ROOT}")
    write(f"Branch: {branch}")

    if branch != "feat/sidebar-primitives":
        raise RuntimeError(f"Wrong branch: {branch}")

    run_git(["status", "--short"])

    records = inspect_files()
    inspect_full_context(records)

    targets = [
        ROOT / "packages/ui/src/components/data-table/data-table.tsx",
        ROOT / "packages/ui/src/components/data-table/index.ts",
        ROOT / "packages/ui/src/hooks/use-table-url-state.ts",
        ROOT / "apps/web/src/components/data-table.ts",
    ]

    write("\n===== DataTable implementation files =====")
    for path in targets:
        if not path.exists():
            write(f"\nMISSING: {path.relative_to(ROOT)}")
            continue

        content = path.read_text(encoding="utf-8").splitlines()
        write(f"\n--- {path.relative_to(ROOT)} ({len(content)} lines) ---")
        for number, line in enumerate(content, 1):
            write(f"{number:4}: {line}")

    run_git(["diff", "--check"])
    run_git(["diff", "--stat"])
    run_git(["diff", "--cached", "--stat"])

    write("\nInspection completed. No source files modified.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        write(f"\nERROR: {exc}")
        sys.exit(1)
