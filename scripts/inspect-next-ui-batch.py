
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "shadcn-admin-main" / "src"
KUMO_ROOT = ROOT / "packages" / "ui" / "src"
REGISTRY_FILE = ROOT / "registry" / "registry.json"

COMPONENTS = [
    "alert",
    "alert-dialog",
    "avatar",
    "card",
    "checkbox",
    "collapsible",
    "radio-group",
    "scroll-area",
    "sheet",
    "skeleton",
    "switch",
    "tabs",
]

def section(title):
    print(f"\n{'=' * 88}\n{title}\n{'=' * 88}")

def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""

def find_component(root, name):
    candidates = [
        root / "components" / "ui" / f"{name}.tsx",
        root / "components" / "ui" / f"{name}.ts",
        root / "components" / f"{name}.tsx",
        root / "components" / f"{name}.ts",
    ]
    for path in candidates:
        if path.is_file():
            return path

    # Fallback: locate files by basename under the component tree.
    component_root = root / "components"
    if component_root.exists():
        matches = sorted(
            p for p in component_root.rglob(f"{name}.*")
            if p.suffix in {".ts", ".tsx"}
            and "node_modules" not in p.parts
        )
        if matches:
            return matches[0]

    return None

def imports(source):
    pattern = re.compile(
        r"""(?:import|export)\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?["']([^"']+)["']"""
    )
    return sorted(set(pattern.findall(source)))

def package_info(path):
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Cannot parse {path}: {exc}")
        return {}

    result = {}
    for group in ("dependencies", "peerDependencies", "devDependencies"):
        result[group] = data.get(group, {})
    return result

def registry_names():
    if not REGISTRY_FILE.is_file():
        return set()
    try:
        data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
        return {
            item.get("name")
            for item in data.get("items", [])
            if isinstance(item, dict)
        }
    except Exception as exc:
        print(f"Cannot parse registry: {exc}")
        return set()

def show_file(label, path):
    print(f"\n--- {label}: {path.relative_to(ROOT)}")
    source = read_text(path)
    print("Imports:")
    for item in imports(source):
        print(f"  {item}")
    print("Source:")
    for number, line in enumerate(source.splitlines(), 1):
        print(f"{number:4}: {line}")

def main():
    if not SOURCE_ROOT.is_dir():
        raise SystemExit(
            f"Source repository not found: {SOURCE_ROOT}\n"
            "Expected shadcn-admin-main/src beside this script's repository."
        )

    registered = registry_names()
    source_package = package_info(
        ROOT / "shadcn-admin-main" / "package.json"
    )
    kumo_package = package_info(ROOT / "packages" / "ui" / "package.json")

    section("12 COMPONENTS: SOURCE / KUMO IMPLEMENTATION / REGISTRY")

    for name in COMPONENTS:
        source_file = find_component(SOURCE_ROOT, name)
        kumo_file = find_component(KUMO_ROOT, name)

        print(f"\n\n{'#' * 88}")
        print(f"COMPONENT: {name}")
        print(f"shadcn-admin: {source_file.relative_to(ROOT) if source_file else 'NOT FOUND'}")
        print(f"Kumo UI:      {kumo_file.relative_to(ROOT) if kumo_file else 'NOT FOUND'}")
        print(f"Registry:     {'REGISTERED' if name in registered else 'NOT REGISTERED'}")

        if source_file:
            show_file("SOURCE", source_file)
        if kumo_file:
            show_file("KUMO", kumo_file)

    section("PACKAGE DEPENDENCIES")

    for label, packages in (
        ("shadcn-admin", source_package),
        ("Kumo UI", kumo_package),
    ):
        print(f"\n[{label}]")
        for group, deps in packages.items():
            print(f"\n{group}:")
            for name, version in sorted(deps.items()):
                print(f"  {name}: {version}")

    section("REGISTRY ITEMS")
    print("Registered items:")
    for name in sorted(registered):
        print(f"  {name}")

    section("RELATED KUMO UI COMPONENT FILES")
    component_root = KUMO_ROOT / "components"
    for name in COMPONENTS:
        matches = sorted(
            p for p in component_root.rglob(f"{name}.*")
            if p.suffix in {".ts", ".tsx"}
            and "node_modules" not in p.parts
        ) if component_root.exists() else []
        if matches:
            print(f"\n{name}:")
            for path in matches:
                print(f"  {path.relative_to(ROOT)}")

    print("\n\nAudit completed. No files were modified.")

if __name__ == "__main__":
    main()
