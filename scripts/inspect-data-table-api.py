
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

def show(title, content):
    print(f"\n{'=' * 20} {title} {'=' * 20}")
    print(content)

def read(path):
    return (ROOT / path).read_text(encoding="utf-8")

# 1. Public exports
show(
    "DataTable index.ts",
    read("packages/ui/src/components/data-table/index.ts")
)

# 2. Package dependencies and exports
package = json.loads(read("packages/ui/package.json"))

show(
    "Package dependencies",
    json.dumps({
        "dependencies": package.get("dependencies", {}),
        "peerDependencies": package.get("peerDependencies", {}),
        "devDependencies": package.get("devDependencies", {}),
    }, indent=2, ensure_ascii=False)
)

show(
    "Package exports",
    json.dumps({
        key: value
        for key, value in package.get("exports", {}).items()
        if "data-table" in key
    }, indent=2, ensure_ascii=False)
)

# 3. DataTable source files and imports
directory = ROOT / "packages/ui/src/components/data-table"

for path in sorted(directory.glob("*.tsx")):
    content = path.read_text(encoding="utf-8")
    imports = [
        line for line in content.splitlines()
        if line.startswith("import ")
        or line.startswith("} from ")
    ]
    show(
        f"Source: {path.name}",
        "\n".join(imports)
    )

# 4. Existing registry structure
registry = json.loads(read("registry/registry.json"))

show(
    "Registry top-level keys",
    json.dumps(list(registry.keys()), ensure_ascii=False)
)

items = registry.get("items", [])

show(
    "Existing registry items",
    json.dumps([
        {
            "name": item.get("name"),
            "type": item.get("type"),
            "dependencies": item.get("dependencies"),
            "registryDependencies": item.get("registryDependencies"),
            "files": item.get("files"),
        }
        for item in items
    ], indent=2, ensure_ascii=False)
)

# 5. TanStack references in Kumo source
matches = []
for base in [ROOT / "packages/ui/src", ROOT / "apps/web/src"]:
    for path in base.rglob("*"):
        if path.suffix not in {".ts", ".tsx"}:
            continue
        content = path.read_text(encoding="utf-8")
        for number, line in enumerate(content.splitlines(), 1):
            if "@tanstack/react-table" in line:
                matches.append(
                    f"{path.relative_to(ROOT)}:{number}: {line.strip()}"
                )

show("TanStack references", "\n".join(matches) or "(none)")
