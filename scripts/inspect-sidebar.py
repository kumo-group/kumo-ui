#!/usr/bin/env python3
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

SIDEBAR = ROOT / "packages/ui/src/components/sidebar.tsx"
CSS_ROOTS = [
    ROOT / "packages/ui/src",
    ROOT / "packages/theme/src",
]

API = [
    "SidebarProvider", "Sidebar", "SidebarTrigger",
    "SidebarRail", "SidebarInset", "SidebarInput",
    "SidebarHeader", "SidebarFooter", "SidebarSeparator",
    "SidebarContent", "SidebarGroup", "SidebarGroupLabel",
    "SidebarGroupAction", "SidebarGroupContent",
    "SidebarMenu", "SidebarMenuItem", "SidebarMenuButton",
    "SidebarMenuAction", "SidebarMenuBadge",
    "SidebarMenuSkeleton", "SidebarMenuSub",
    "SidebarMenuSubItem", "SidebarMenuSubButton",
    "useSidebar",
]

def main():
    if not SIDEBAR.is_file():
        sys.exit(f"Sidebar not found: {SIDEBAR}")

    source = SIDEBAR.read_text(encoding="utf-8")
    lines = source.splitlines()

    print("=== Sidebar API declarations and exports ===")

    for name in API:
        matches = [
            (i, line.strip())
            for i, line in enumerate(lines, 1)
            if re.search(rf"\b{re.escape(name)}\b", line)
        ]

        print(f"\n{name}:")
        if not matches:
            print("  NOT FOUND")
            continue

        for number, line in matches:
            print(f"  {number}: {line}")

    print("\n=== Sidebar CSS variable references ===")

    refs = sorted(set(re.findall(r"var\((--sidebar-[\w-]+)", source)))
    for name in refs:
        print(f"  {name}")

    print("\n=== CSS variable definitions ===")

    found = set()

    for root in CSS_ROOTS:
        if not root.exists():
            continue

        for path in root.rglob("*.css"):
            try:
                content = path.read_text(encoding="utf-8")
            except OSError:
                continue

            for name in re.findall(r"(--sidebar-[\w-]+)\s*:", content):
                found.add(name)
                print(f"  {name}: {path.relative_to(ROOT)}")

    missing = sorted(set(refs) - found)

    print("\n=== Summary ===")
    print(f"Referenced variables: {len(refs)}")
    print(f"Defined variables: {len(found)}")
    print(f"Referenced but undefined: {len(missing)}")

    for name in missing:
        print(f"  MISSING: {name}")

if __name__ == "__main__":
    main()