
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

targets = [
    ROOT / "packages/ui/src/components",
    ROOT / "packages/ui/package.json",
    ROOT / "registry/registry.json",
]

keywords = (
    "dropdown-menu",
    "separator",
    "button",
    "sidebar",
)

for target in targets:
    if target.is_file():
        print(f"\n{'=' * 80}\nFILE: {target.relative_to(ROOT)}\n{'=' * 80}")
        print(target.read_text(errors="replace"))
        continue

    if not target.is_dir():
        print(f"NOT FOUND: {target}")
        continue

    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue

        if path.suffix not in {".tsx", ".ts", ".json"}:
            continue

        if not any(key in path.stem.lower() for key in keywords):
            continue

        print(f"\n{'=' * 80}\nFILE: {path.relative_to(ROOT)}\n{'=' * 80}")
        print(path.read_text(errors="replace"))
