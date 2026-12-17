from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps/registry-test"

NEEDLES = (
    "@/components/ui/button",
    "@/components/ui/button.tsx",
)

SCAN_DIRS = (
    APP / "src",
    APP / "scripts",
)

SCAN_FILES = (
    APP / "components.json",
    APP / "tsconfig.json",
    APP / "tsconfig.app.json",
    APP / "vite.config.ts",
)

def check_references():
    files = []

    for directory in SCAN_DIRS:
        if directory.exists():
            files.extend(p for p in directory.rglob("*") if p.is_file())

    files.extend(p for p in SCAN_FILES if p.is_file())

    for path in sorted(set(files)):
        try:
            content = path.read_text(errors="replace")
        except OSError:
            continue

        for needle in NEEDLES:
            if needle in content:
                print(f"[STOP] Actual registry-test source/config reference: {path.relative_to(ROOT)}")
                return False

    print("[OK] No legacy Button path references in registry-test source/config")
    return True

if not check_references():
    sys.exit(1)