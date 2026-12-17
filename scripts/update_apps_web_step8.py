
#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps/web/src/App.tsx"
LOG = ROOT / "1.txt"

ICON_IMPORT = '''import {
  Blocks,
  Calendar,
  Home,
  Inbox,
  Search,
  Settings,
} from "lucide-react"
'''

SIDEBAR_IMPORT = 'import { SidebarProvider } from "@kumo-group/ui/components/sidebar"'
NEW_SIDEBAR_IMPORT = 'import { SidebarInset, SidebarProvider } from "@kumo-group/ui/components/sidebar"'


def run():
    logs = []

    if not APP.is_file():
        raise RuntimeError(f"App.tsx not found: {APP}")

    content = APP.read_text(encoding="utf-8")
    updated = content

    if ICON_IMPORT in updated:
        updated = updated.replace(ICON_IMPORT, "", 1)
        logs.append("PASS: removed unused lucide-react imports")
    elif "from \"lucide-react\"" in updated:
        raise RuntimeError("Unexpected lucide-react import; refusing to rewrite")
    else:
        logs.append("INFO: unused lucide-react imports already removed")

    if SIDEBAR_IMPORT in updated:
        updated = updated.replace(SIDEBAR_IMPORT, NEW_SIDEBAR_IMPORT, 1)
        logs.append("PASS: added SidebarInset import")
    elif NEW_SIDEBAR_IMPORT in updated:
        logs.append("INFO: SidebarInset import already exists")
    else:
        raise RuntimeError("Sidebar import does not match expected source")

    if "<SidebarInset>" not in updated:
        raise RuntimeError("SidebarInset usage not found")

    if updated != content:
        APP.write_text(updated, encoding="utf-8")

    logs.append("PASS: apps/web Sidebar imports corrected")
    logs.append("INFO: build and typecheck deferred to unified verification")
    return logs


def main():
    logs = []
    try:
        logs = run()
        code = 0
    except Exception as exc:
        logs.append(f"FAIL: {type(exc).__name__}: {exc}")
        code = 1

    LOG.write_text("\n".join(logs) + "\n", encoding="utf-8")
    print("\n".join(logs))
    return code


if __name__ == "__main__":
    sys.exit(main())
