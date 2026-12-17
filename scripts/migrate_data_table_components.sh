
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SOURCE="shadcn-admin-main/src/components/data-table"
TARGET="packages/ui/src/components/data-table"
UTILS="packages/ui/src/lib/utils.ts"
PACKAGE="packages/ui/package.json"

FILES=(
  bulk-actions.tsx
  column-header.tsx
  faceted-filter.tsx
  pagination.tsx
  toolbar.tsx
  view-options.tsx
  index.ts
)

echo "== DataTable migration preflight =="

for file in "${FILES[@]}"; do
  if [[ ! -f "$SOURCE/$file" ]]; then
    echo "ERROR: missing source: $SOURCE/$file"
    exit 1
  fi
  if [[ -e "$TARGET/$file" ]]; then
    echo "ERROR: target already exists: $TARGET/$file"
    exit 1
  fi
done

if [[ ! -f "$UTILS" || ! -f "$PACKAGE" ]]; then
  echo "ERROR: missing @kumo/ui package files"
  exit 1
fi

if grep -q "export function getPageNumbers" "$UTILS"; then
  echo "ERROR: getPageNumbers already exists in $UTILS"
  exit 1
fi

if grep -q '"./components/data-table"' "$PACKAGE"; then
  echo "ERROR: DataTable package export already exists"
  exit 1
fi

if ! grep -q '"name"[[:space:]]*:[[:space:]]*"@kumo/ui"' "$PACKAGE"; then
  echo "ERROR: unexpected package name in $PACKAGE"
  exit 1
fi

echo "Preflight passed."

mkdir -p "$TARGET"

echo "== Copying DataTable components =="

for file in "${FILES[@]}"; do
  cp "$SOURCE/$file" "$TARGET/$file"
done

echo "== Rewriting package-local imports =="

python3 <<'PY'
from pathlib import Path
import re

target = Path("packages/ui/src/components/data-table")

for path in target.glob("*.tsx"):
    source = path.read_text()

    source = source.replace(
        '"@/lib/utils"',
        '"../lib/utils"'
    ).replace(
        "'@/lib/utils'",
        "'../lib/utils'"
    )

    source = source.replace(
        '"@/components/ui/',
        '"../'
    ).replace(
        "'@/components/ui/",
        "'../"
    )

    source = source.replace(
        '"@/components/data-table/',
        '"./'
    ).replace(
        "'@/components/data-table/",
        "'./"
    )

    path.write_text(source)

PY

echo "== Adding getPageNumbers =="

cat >> "$UTILS" <<'TS'

/**
 * Returns the visible page numbers and ellipses for pagination.
 *
 * @param currentPage - Current page number (1-based)
 * @param totalPages - Total number of pages
 * @returns Array of page numbers and ellipsis strings
 */
export function getPageNumbers(currentPage: number, totalPages: number) {
  const maxVisiblePages = 5
  const rangeWithDots: (number | string)[] = []

  if (totalPages <= maxVisiblePages) {
    for (let i = 1; i <= totalPages; i++) {
      rangeWithDots.push(i)
    }
  } else {
    rangeWithDots.push(1)

    if (currentPage <= 3) {
      for (let i = 2; i <= 4; i++) {
        rangeWithDots.push(i)
      }
      rangeWithDots.push("...", totalPages)
    } else if (currentPage >= totalPages - 2) {
      rangeWithDots.push("...")
      for (let i = totalPages - 3; i <= totalPages; i++) {
        rangeWithDots.push(i)
      }
    } else {
      rangeWithDots.push("...")
      for (let i = currentPage - 1; i <= currentPage + 1; i++) {
        rangeWithDots.push(i)
      }
      rangeWithDots.push("...", totalPages)
    }
  }

  return rangeWithDots
}
TS

echo "== Updating package exports =="

python3 <<'PY'
import json
from pathlib import Path

path = Path("packages/ui/package.json")
data = json.loads(path.read_text())

exports = data.setdefault("exports", {})
exports["./components/data-table"] = "./src/components/data-table/index.ts"
exports["./components/data-table/*"] = "./src/components/data-table/*.tsx"

path.write_text(json.dumps(data, indent=2) + "\n")
PY

echo "== Installing direct dependency =="

pnpm --filter @kumo/ui add @radix-ui/react-icons

echo "== Typecheck =="

pnpm --filter @kumo/ui typecheck

echo "== Lint =="

pnpm --filter @kumo/ui lint

echo
echo "DataTable migration completed."
echo "Migrated files:"
for file in "${FILES[@]}"; do
  echo "  $TARGET/$file"
done

