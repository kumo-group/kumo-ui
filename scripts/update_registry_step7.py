#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "registry/registry.json"
LOG = ROOT / "1.txt"

ITEMS = [
    {
        "name": "sidebar",
        "type": "registry:ui",
        "title": "Sidebar",
        "description": "Composable responsive sidebar primitives.",
        "dependencies": ["@kumo-group/ui"],
        "files": [{
            "path": "components/sidebar/sidebar.ts",
            "type": "registry:ui",
            "target": "components/sidebar.ts",
        }],
    },
    {
        "name": "config-drawer",
        "type": "registry:ui",
        "title": "Config Drawer",
        "description": "Appearance and layout configuration drawer.",
        "dependencies": ["@kumo-group/ui"],
        "files": [{
            "path": "components/config-drawer/config-drawer.ts",
            "type": "registry:ui",
            "target": "components/config-drawer.ts",
        }],
    },
]

SOURCES = {
    "components/sidebar/sidebar.ts": (
        'export * from "@kumo-group/ui/components/sidebar"\n'
    ),
    "components/config-drawer/config-drawer.ts": (
        'export { ConfigDrawer } from "@kumo-group/ui/components/config-drawer"\n'
        'export type { ConfigDrawerProps } from "@kumo-group/ui/components/config-drawer"\n'
    ),
}


def run() -> list[str]:
    logs = []

    if not REGISTRY.is_file():
        raise RuntimeError("registry/registry.json 不存在")

    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    items = data.get("items")

    if not isinstance(items, list):
        raise RuntimeError("Registry items 不是数组")

    existing = {item.get("name"): item for item in items}

    for name in ("sidebar", "config-drawer"):
        if name in existing:
            expected = next(x for x in ITEMS if x["name"] == name)
            if existing[name] != expected:
                raise RuntimeError(
                    f"Registry 条目 {name} 已存在但内容不同，拒绝覆盖"
                )
            logs.append(f"INFO: Registry item already exists: {name}")

    for relative, content in SOURCES.items():
        path = ROOT / "registry" / relative
        path.parent.mkdir(parents=True, exist_ok=True)

        if path.exists():
            if path.read_text(encoding="utf-8") != content:
                raise RuntimeError(f"目标文件已存在且内容不同: {path}")
            logs.append(f"INFO: source already exists: {relative}")
        else:
            path.write_text(content, encoding="utf-8")
            logs.append(f"PASS: created registry/{relative}")

    for item in ITEMS:
        if item["name"] not in existing:
            items.append(item)
            logs.append(f"PASS: added Registry item: {item['name']}")

    REGISTRY.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    logs.append("PASS: updated registry/registry.json")
    logs.append("INFO: Registry build and consumer validation deferred")
    return logs


def main() -> int:
    logs = []
    try:
        logs = run()
        return_code = 0
    except Exception as exc:
        logs.append(f"FAIL: {type(exc).__name__}: {exc}")
        return_code = 1

    LOG.write_text("\n".join(logs) + "\n", encoding="utf-8")
    print("\n".join(logs))
    return return_code


if __name__ == "__main__":
    sys.exit(main())