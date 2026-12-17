
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

def show(title, value):
    print(f"\n{'=' * 16} {title} {'=' * 16}")
    print(value)

# Existing registry source files
for rel in [
    "registry/components/button/button.tsx",
    "registry/components/command-menu/command-menu.tsx",
    "registry/components/header/header.tsx",
    "registry/components/top-nav/top-nav.tsx",
    "registry/lib/utils.ts",
]:
    path = ROOT / rel
    if path.exists():
        show(rel, path.read_text(encoding="utf-8"))

# Full DataTable source, including imports and JSX
for path in sorted((ROOT / "packages/ui/src/components/data-table").glob("*.tsx")):
    show(
        f"packages/ui/src/components/data-table/{path.name}",
        path.read_text(encoding="utf-8")
    )

# URL state hook public API
show(
    "use-table-url-state.ts",
    (ROOT / "packages/ui/src/hooks/use-table-url-state.ts").read_text(encoding="utf-8")
)

# Build and TypeScript configuration
for rel in [
    "packages/ui/tsconfig.json",
    "packages/ui/tsconfig.build.json",
    "packages/ui/package.json",
    "registry/registry.json",
]:
    path = ROOT / rel
    if path.exists():
        show(rel, path.read_text(encoding="utf-8"))

