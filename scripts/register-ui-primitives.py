
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

PACKAGE_FILE = ROOT / "packages/ui/package.json"
REGISTRY_FILE = ROOT / "registry/registry.json"

REGISTRY_DIR = ROOT / "registry/components/ui-primitives"
REGISTRY_SOURCE = REGISTRY_DIR / "ui-primitives.ts"

COMPONENTS = {
    "alert": [
        "Alert",
        "AlertTitle",
        "AlertDescription",
    ],
    "alert-dialog": [
        "AlertDialog",
        "AlertDialogPortal",
        "AlertDialogOverlay",
        "AlertDialogTrigger",
        "AlertDialogContent",
        "AlertDialogHeader",
        "AlertDialogFooter",
        "AlertDialogTitle",
        "AlertDialogDescription",
        "AlertDialogAction",
        "AlertDialogCancel",
    ],
    "avatar": [
        "Avatar",
        "AvatarImage",
        "AvatarFallback",
    ],
    "card": [
        "Card",
        "CardHeader",
        "CardFooter",
        "CardTitle",
        "CardAction",
        "CardDescription",
        "CardContent",
    ],
    "checkbox": [
        "Checkbox",
    ],
    "collapsible": [
        "Collapsible",
        "CollapsibleTrigger",
        "CollapsibleContent",
    ],
    "radio-group": [
        "RadioGroup",
        "RadioGroupItem",
    ],
    "scroll-area": [
        "ScrollArea",
        "ScrollBar",
    ],
    "sheet": [
        "Sheet",
        "SheetTrigger",
        "SheetClose",
        "SheetContent",
        "SheetHeader",
        "SheetFooter",
        "SheetTitle",
        "SheetDescription",
    ],
    "skeleton": [
        "Skeleton",
    ],
    "switch": [
        "Switch",
    ],
    "tabs": [
        "Tabs",
        "TabsList",
        "TabsTrigger",
        "TabsContent",
    ],
}


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RuntimeError(f"Required file not found: {path}")
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON in {path}: {exc}")


def build_registry_source():
    lines = [
        "// Kumo UI primitive components.",
        "// Implementations are provided by @kumo-group/ui.",
        "",
    ]

    for component, exports in COMPONENTS.items():
        lines.append(
            "export {"
        )
        lines.extend(f"  {name}," for name in exports)
        lines.append(
            f'}} from "@kumo-group/ui/components/{component}"'
        )
        lines.append("")

    return "\n".join(lines)


def main():
    package = load_json(PACKAGE_FILE)
    registry = load_json(REGISTRY_FILE)

    # Validate every implementation before modifying anything.
    component_root = ROOT / "packages/ui/src/components"

    missing = []
    for component in COMPONENTS:
        path = component_root / f"{component}.tsx"
        if not path.is_file():
            missing.append(path.relative_to(ROOT))

    if missing:
        raise RuntimeError(
            "Missing component source files:\n"
            + "\n".join(f"  {path}" for path in missing)
        )

    # The package already exposes individual component entry points
    # through this wildcard export. Do not add redundant exports.
    package_exports = package.get("exports", {})
    if "./components/*" not in package_exports:
        raise RuntimeError(
            'Missing package export "./components/*". '
            "Cannot safely create the Registry entry."
        )

    items = registry.get("items")
    if not isinstance(items, list):
        raise RuntimeError("registry.json does not contain an items array")

    registry_name = "ui-primitives"

    existing = [
        item for item in items
        if isinstance(item, dict)
        and item.get("name") == registry_name
    ]

    if len(existing) > 1:
        raise RuntimeError(
            f"Duplicate Registry items named {registry_name}"
        )

    registry_item = {
        "name": registry_name,
        "type": "registry:ui",
        "title": "UI Primitives",
        "description": (
            "Common composable UI primitives provided by Kumo UI."
        ),
        "dependencies": [
            "@kumo-group/ui",
        ],
        "files": [
            {
                "path": (
                    "registry/components/ui-primitives/"
                    "ui-primitives.ts"
                ),
                "type": "registry:ui",
                "target": "components/ui-primitives.ts",
            }
        ],
    }

    source = build_registry_source()

    # All validation is complete. Write the Registry source and metadata.
    REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
    REGISTRY_SOURCE.write_text(source, encoding="utf-8")

    if existing:
        index = items.index(existing[0])
        items[index] = registry_item
        action = "Updated"
    else:
        items.append(registry_item)
        action = "Added"

    REGISTRY_FILE.write_text(
        json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"{action} Registry item: {registry_name}")
    print(f"Created: {REGISTRY_SOURCE.relative_to(ROOT)}")
    print(f"Components: {len(COMPONENTS)}")

    for component, exports in COMPONENTS.items():
        print(f"  {component}: {len(exports)} exports")

    print("\nNo component implementation files or package dependencies changed.")


if __name__ == "__main__":
    main()
