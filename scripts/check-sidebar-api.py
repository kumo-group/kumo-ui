#!/usr/bin/env python3
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

SIDEBAR = ROOT / "packages/ui/src/components/sidebar.tsx"
CSS_FILES = [
    ROOT / "packages/ui/src/globals.css",
    ROOT / "packages/theme/src/globals.css",
]

EXPECTED_API = [
    "SidebarProvider",
    "Sidebar",
    "SidebarTrigger",
    "SidebarRail",
    "SidebarInset",
    "SidebarInput",
    "SidebarHeader",
    "SidebarFooter",
    "SidebarSeparator",
    "SidebarContent",
    "SidebarGroup",
    "SidebarGroupLabel",
    "SidebarGroupAction",
    "SidebarGroupContent",
    "SidebarMenu",
    "SidebarMenuItem",
    "SidebarMenuButton",
    "SidebarMenuAction",
    "SidebarMenuBadge",
    "SidebarMenuSkeleton",
    "SidebarMenuSub",
    "SidebarMenuSubItem",
    "SidebarMenuSubButton",
    "useSidebar",
]

EXPECTED_CSS = [
    "--sidebar-background",
    "--sidebar-foreground",
    "--sidebar-primary",
    "--sidebar-primary-foreground",
    "--sidebar-accent",
    "--sidebar-accent-foreground",
    "--sidebar-border",
    "--sidebar-ring",
]

def main():
    if not SIDEBAR.is_file():
        sys.exit(f"Sidebar not found: {SIDEBAR}")

    source = SIDEBAR.read_text(encoding="utf-8")

    print("=== Sidebar API ===")

    missing = []
    for name in EXPECTED_API:
        pattern = rf"\bexport\s+(?:const|function|class|type|interface)\s+{name}\b"
        if re.search(pattern, source):
            print(f"[OK] {name}")
        else:
            missing.append(name)
            print(f"[MISSING] {name}")

    print("\n=== Sidebar CSS Variables ===")

    css = ""
    for path in CSS_FILES:
        if path.is_file():
            css += path.read_text(encoding="utf-8") + "\n"

    missing_css = []
    for name in EXPECTED_CSS:
        if re.search(rf"{re.escape(name)}\s*:", css):
            print(f"[OK] {name}")
        else:
            missing_css.append(name)
            print(f"[MISSING] {name}")

    print("\n=== Summary ===")
    print(f"Missing API: {len(missing)}")
    print(f"Missing CSS variables: {len(missing_css)}")

    if missing:
        print("API needs attention:", ", ".join(missing))

    if missing_css:
        print("CSS needs attention:", ", ".join(missing_css))

    if missing or missing_css:
        sys.exit(1)

if __name__ == "__main__":
    main()