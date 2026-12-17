
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "apps/web/src"

if not SRC.is_dir():
    raise SystemExit(f"Source directory not found: {SRC}")

# Print the application entry files in full.
for relative in ("App.tsx", "main.tsx"):
    path = SRC / relative
    if path.is_file():
        print(f"\n{'=' * 80}\nFILE: {path.relative_to(ROOT)}\n{'=' * 80}")
        print(path.read_text(encoding="utf-8", errors="replace"))

# Find existing layout and navigation implementations.
needles = re.compile(
    r"SidebarTrigger|SidebarProvider|<header|<nav|TopNav|SearchButton|"
    r"navigation|activeTab|setActive|onNavigate",
    re.IGNORECASE,
)

for path in sorted(SRC.rglob("*")):
    if not path.is_file() or path.suffix not in {".tsx", ".ts"}:
        continue
    if path.name in {"App.tsx", "main.tsx"}:
        continue

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    hits = [i for i, line in enumerate(lines) if needles.search(line)]
    if not hits:
        continue

    print(f"\n{'=' * 80}\nFILE: {path.relative_to(ROOT)}\n{'=' * 80}")

    shown = set()
    for i in hits:
        start = max(0, i - 3)
        end = min(len(lines), i + 5)
        for j in range(start, end):
            if j not in shown:
                print(f"{j + 1:4}: {lines[j]}")
                shown.add(j)
        print("    ...")

print("\nInspection complete.")
