
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

candidates = [
    ROOT.parent / "shadcn-admin-main" / "src",
    ROOT / "shadcn-admin-main" / "src",
]

SOURCE = next((p for p in candidates if p.is_dir()), None)

if SOURCE is None:
    raise SystemExit(
        "Cannot find shadcn-admin-main/src. "
        "Please check the source repository location."
    )

KEYWORDS = (
    "header",
    "navbar",
    "navigation",
    "top-nav",
    "topbar",
)

def relevant(path):
    name = path.stem.lower()
    return any(key in name for key in KEYWORDS)

files = sorted(
    p for p in SOURCE.rglob("*")
    if p.is_file()
    and p.suffix in {".tsx", ".ts"}
    and relevant(p)
)

print("=== HEADER / NAVIGATION FILES ===")
for path in files:
    print(path.relative_to(SOURCE))

print("\n=== SOURCE CONTENT ===")

for path in files:
    print("\n" + "=" * 80)
    print(f"FILE: {path.relative_to(SOURCE)}")
    print("=" * 80)
    print(path.read_text(errors="replace"))

print("\n=== RELATED REFERENCES ===")

for path in sorted(SOURCE.rglob("*")):
    if not path.is_file() or path.suffix not in {".tsx", ".ts"}:
        continue

    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        continue

    for number, line in enumerate(lines, 1):
        if any(key in line.lower() for key in (
            "Header",
            "Navbar",
            "TopNav",
            "NavigationMenu",
        )):
            print(f"{path.relative_to(SOURCE)}:{number}: {line.strip()}")
