
#!/usr/bin/env python3

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "packages/ui/src/components/data-table"

def main():
    print(f"Source: {SOURCE}")

    if not SOURCE.is_dir():
        print("ERROR: source directory not found")
        return 1

    files = sorted(SOURCE.glob("*.tsx")) + sorted(SOURCE.glob("*.ts"))

    if not files:
        print("No TypeScript source files found.")
        return 1

    for path in files:
        print(f"\n{'=' * 80}")
        print(path.relative_to(ROOT))
        print('=' * 80)

        try:
            print(path.read_text(encoding="utf-8"))
        except OSError as exc:
            print(f"ERROR: {exc}")
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
