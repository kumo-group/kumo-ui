
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

NEEDLES = (
    "useReactTable",
    "getCoreRowModel",
    "getHeaderGroups",
    "getVisibleCells",
    "flexRender",
    "useTableUrlState",
    "DataTableToolbar",
    "DataTablePagination",
)

def emit(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        # 日志本身不产生尾随空格
        f.write(message.rstrip() + "\n")

def git(*args):
    p = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if p.returncode:
        raise RuntimeError(p.stdout)
    return p.stdout

def main():
    branch = git("branch", "--show-current").strip()
    if branch != "feat/sidebar-primitives":
        raise RuntimeError(f"Wrong branch: {branch}")

    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            "\n===== Step 3 locate table pages "
            + datetime.now().isoformat(timespec="seconds")
            + " =====\n"
        )

    emit(f"Branch: {branch}")

    tracked = git(
        "ls-files",
        "apps/web/src",
        "apps/web",
    ).splitlines()

    emit("\n===== Tracked table-related files =====")
    count = 0

    for relative in tracked:
        path = ROOT / relative
        if not path.is_file() or path.suffix not in (".ts", ".tsx"):
            continue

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

        count += 1
        emit(f"\n--- {relative} ---")
        for number, line, keys in hits:
            emit(f"{number}: {line[:240]}")
            emit("  matches: " + ", ".join(keys))

    emit(f"\nMatched files: {count}")

    emit("\n===== Candidate page files =====")
    for relative in tracked:
        lower = relative.lower()
        if (
            relative.endswith((".tsx", ".ts"))
            and any(key in lower for key in (
                "task", "user", "data-table", "datatable"
            ))
        ):
            emit(relative)

    emit("\n===== Git status =====")
    for line in git("status", "--short").splitlines():
        emit(line)

    emit("\n===== Source diff check (exclude temporary log) =====")
    p = subprocess.run(
        ["git", "diff", "--check", "--", ".", ":!1.txt"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    emit(p.stdout.rstrip())
    emit(f"exit code: {p.returncode}")

    emit("\nInspection completed.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit(f"ERROR: {exc}")
        sys.exit(1)
