
#!/usr/bin/env python3
"""Disable the Fast Refresh export rule for shadcn UI components only."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "apps/registry-test/eslint.config.js"

RULE_BLOCK = """  {
    files: [
      'src/components/ui/**/*.{ts,tsx}',
      '@/components/ui/**/*.{ts,tsx}',
    ],
    rules: {
      'react-refresh/only-export-components': 'off',
    },
  },
"""

def main() -> int:
    if not CONFIG.is_file():
        print(f"[ERROR] Config not found: {CONFIG}")
        return 1

    content = CONFIG.read_text(encoding="utf-8")

    if "'src/components/ui/**/*.{ts,tsx}'" in content:
        print("[SKIP] UI component rule configuration already exists.")
        return 0

    if not content.rstrip().endswith("])"):
        print("[ERROR] Unexpected ESLint config structure; no changes made.")
        return 1

    updated = content.rstrip()
    updated = updated[:-2].rstrip()

    if not updated.endswith(","):
        updated += ","

    updated += "\n" + RULE_BLOCK + "])\n"

    CONFIG.write_text(updated, encoding="utf-8")
    print(f"[OK] Updated: {CONFIG.relative_to(ROOT)}")
    print("[OK] Fast Refresh rule disabled only for the two UI component paths.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
