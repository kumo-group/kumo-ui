
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

NEEDLES = (
    "useReactTable",
    "getCoreRowModel",
    "getFilteredRowModel",
    "getPaginationRowModel",
    "getSortedRowModel",
    "getHeaderGroups",
    "getVisibleCells",
    "flexRender",
    "useTableUrlState",
    "DataTable",
    "DataTableToolbar",
    "DataTablePagination",
    "TableHeader",
    "TableBody",
)

def run(*args):
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout

def emit(value=""):
    line = str(value).rstrip()
    print(line)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")

def main():
    branch = run("branch", "--show-current").strip()
    if branch != "feat/sidebar-primitives":
        raise RuntimeError(f"Wrong branch: {branch}")

    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            "\n===== Step 3 full repository table scan "
            + datetime.now().isoformat(timespec="seconds")
            + " =====\n"
        )

    emit(f"Branch: {branch}")

    tracked = run("ls-files").splitlines()
    source_files = [
        ROOT / p for p in tracked
        if Path(p).suffix in (".ts", ".tsx")
        and (ROOT / p).is_file()
    ]

    emit(f"Tracked TS/TSX files: {len(source_files)}")
    emit("\n===== Table-related source files =====")

    matched = 0
    for path in source_files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            continue

        hits = []
        for number, line in enumerate(lines, 1):
            keys = [key for key in NEEDLES if key in line]
            if keys:
                hits.append((number, line.strip(), keys))

        if not hits:
            continue

        matched += 1
        relative = path.relative_to(ROOT)
        emit(f"\n--- {relative} ---")
        for number, line, keys in hits:
            emit(f"{number}: {line[:220]}")
            emit("  matches: " + ", ".join(keys))

    emit(f"\nMatched source files: {matched}")

    emit("\n===== DataTable implementation and exports =====")
    for relative in (
        "packages/ui/src/components/data-table/index.ts",
        "packages/ui/src/components/data-table/data-table.tsx",
        "packages/ui/src/hooks/use-table-url-state.ts",
    ):
        path = ROOT / relative
        emit(f"{relative}: {'exists' if path.is_file() else 'MISSING'}")

    emit("\n===== Git status =====")
    emit(run("status", "--short").rstrip())

    emit("\n===== Source diff check (excluding temporary log) =====")
    result = subprocess.run(
        [
            "git", "diff", "--check", "--",
            ".", ":(exclude)1.txt",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    emit(result.stdout.rstrip())
    emit(f"exit code: {result.returncode}")

    emit("\nScan completed.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit(f"ERROR: {exc}")
        sys.exit(1)
