
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

index_path = ROOT / "packages/ui/src/components/data-table/index.ts"
package_path = ROOT / "packages/ui/package.json"
registry_path = ROOT / "registry/registry.json"

registry_dir = ROOT / "registry/components/data-table"
registry_file = registry_dir / "data-table.ts"

# Read and validate everything before writing.
index = index_path.read_text(encoding="utf-8")
package = json.loads(package_path.read_text(encoding="utf-8"))
registry = json.loads(registry_path.read_text(encoding="utf-8"))

exports = {
    "DataTablePagination": "./pagination",
    "DataTableColumnHeader": "./column-header",
    "DataTableToolbar": "./toolbar",
    "DataTableBulkActions": "./bulk-actions",
    "DataTableFacetedFilter": "./faceted-filter",
    "DataTableViewOptions": "./view-options",
}

for name, source in exports.items():
    line = f"export {{ {name} }} from '{source}'"
    if line not in index:
        index += line + "\n"

# TanStack is part of the public component and hook API.
version = package.get("dependencies", {}).get("@tanstack/react-table")
if not version:
    version = package.get("devDependencies", {}).get("@tanstack/react-table")
if not version:
    raise RuntimeError("Cannot determine @tanstack/react-table version")

dependencies = package.setdefault("dependencies", {})
peer_dependencies = package.setdefault("peerDependencies", {})
dev_dependencies = package.setdefault("devDependencies", {})

dependencies.pop("@tanstack/react-table", None)
peer_dependencies["@tanstack/react-table"] = version
dev_dependencies["@tanstack/react-table"] = version

# Registry exposes one entry point backed by the published package.
registry_dir.mkdir(parents=True, exist_ok=True)

registry_source = '''export {
  DataTablePagination,
  DataTableColumnHeader,
  DataTableToolbar,
  DataTableBulkActions,
  DataTableFacetedFilter,
  DataTableViewOptions,
} from "@kumo-group/ui/components/data-table"

export { useTableUrlState } from "@kumo-group/ui/hooks/use-table-url-state"
'''

existing_items = registry.setdefault("items", [])
existing = next(
    (item for item in existing_items if item.get("name") == "data-table"),
    None,
)

registry_item = {
    "name": "data-table",
    "type": "registry:ui",
    "title": "Data Table",
    "description": "Composable data table components and URL-synchronized table state.",
    "dependencies": [
        "@kumo-group/ui",
        "@tanstack/react-table",
    ],
    "files": [
        {
            "path": "registry/components/data-table/data-table.ts",
            "type": "registry:ui",
            "target": "components/data-table.ts",
        }
    ],
}

if existing is None:
    existing_items.append(registry_item)
else:
    existing_items[existing_items.index(existing)] = registry_item

# Write changes.
index_path.write_text(index, encoding="utf-8")
package_path.write_text(
    json.dumps(package, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8",
)
registry_path.write_text(
    json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8",
)
registry_file.write_text(registry_source, encoding="utf-8")

print("Updated DataTable public exports.")
print("Moved @tanstack/react-table to peerDependencies and devDependencies.")
print("Added Registry item: data-table")
print(f"Created: {registry_file.relative_to(ROOT)}")
