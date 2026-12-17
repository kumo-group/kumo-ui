
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

TARGET="packages/ui/src/components/data-table"
PACKAGE="packages/ui/package.json"

echo "== Preflight =="

for file in \
  bulk-actions.tsx \
  column-header.tsx \
  faceted-filter.tsx \
  pagination.tsx \
  toolbar.tsx \
  view-options.tsx
do
  if [[ ! -f "$TARGET/$file" ]]; then
    echo "ERROR: missing migrated file: $TARGET/$file"
    exit 1
  fi
done

if [[ ! -f "$TARGET/index.ts" ]]; then
  echo "ERROR: missing DataTable index.ts"
  exit 1
fi

if [[ ! -f "$PACKAGE" ]]; then
  echo "ERROR: missing package.json"
  exit 1
fi

echo "== Fixing utils import paths =="

python3 <<'PY'
from pathlib import Path

target = Path("packages/ui/src/components/data-table")

for path in target.glob("*.tsx"):
    source = path.read_text()
    source = source.replace(
        "'../lib/utils'",
        "'../../lib/utils'"
    ).replace(
        '"../lib/utils"',
        '"../../lib/utils"'
    )
    path.write_text(source)

PY

echo "== Aligning TanStack Table to upstream v8 =="

pnpm --filter @kumo/ui add @tanstack/react-table@^8.21.3

echo "== Verifying installed version =="

pnpm --filter @kumo/ui list @tanstack/react-table

echo "== Typecheck =="

pnpm --filter @kumo/ui typecheck

echo "== Lint =="

pnpm --filter @kumo/ui lint

echo
echo "DataTable compatibility fix completed."
