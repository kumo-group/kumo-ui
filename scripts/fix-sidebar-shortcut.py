#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "packages/ui/src/components/sidebar.tsx"

OLD = """    const handleKeyDown = (event: KeyboardEvent) => {
      if (
        event.key === SIDEBAR_KEYBOARD_SHORTCUT &&
        (event.metaKey || event.ctrlKey)
      ) {
        event.preventDefault()
        toggleSidebar()
      }
    }"""

NEW = """    const handleKeyDown = (event: KeyboardEvent) => {
      if (
        event.defaultPrevented ||
        event.key !== SIDEBAR_KEYBOARD_SHORTCUT ||
        !(event.metaKey || event.ctrlKey)
      ) {
        return
      }

      const target = event.target
      if (
        target instanceof Element &&
        target.closest(
          'input, textarea, select, [contenteditable="true"], [role="textbox"], [role="combobox"]'
        )
      ) {
        return
      }

      event.preventDefault()
      toggleSidebar()
    }"""

if not TARGET.is_file():
    raise SystemExit(f"Target not found: {TARGET}")

content = TARGET.read_text(encoding="utf-8")

if NEW in content:
    print("Already patched; no changes.")
    raise SystemExit(0)

if OLD not in content:
    raise SystemExit(
        "Expected keyboard handler not found. "
        "Source may have changed; refusing to modify."
    )

TARGET.write_text(content.replace(OLD, NEW, 1), encoding="utf-8")
print(f"Patched: {TARGET.relative_to(ROOT)}")
