
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="$ROOT/shadcn-admin-main/src/components/data-table"

cd "$ROOT"

if [[ ! -d "$SOURCE" ]]; then
  echo "ERROR: source directory not found: $SOURCE"
  exit 1
fi

FILES=(
  bulk-actions.tsx
  column-header.tsx
  faceted-filter.tsx
  pagination.tsx
  toolbar.tsx
  view-options.tsx
  index.ts
)

for file in "${FILES[@]}"; do
  path="$SOURCE/$file"

  if [[ ! -f "$path" ]]; then
    echo "MISSING: $path"
    continue
  fi

  echo
  echo "============================================================"
  echo "FILE: $file"
  echo "============================================================"
  cat "$path"
done

echo
echo "============================================================"
echo "DEPENDENCY IMPORTS"
echo "============================================================"

grep -R -nE \
  '^(import|export).*from ' \
  "$SOURCE" \
  --include='*.ts' \
  --include='*.tsx' || true

echo
echo "============================================================"
echo "RELATED UI COMPONENTS"
echo "============================================================"

grep -R -nE \
  'from .*components/ui/|from .*hooks/|from .*lib/' \
  "$SOURCE" \
  --include='*.ts' \
  --include='*.tsx' || true

echo
echo "============================================================"
echo "TANSTACK TABLE API USAGE"
echo "============================================================"

grep -R -nE \
  'getFilteredRowModel|getPaginationRowModel|getSortedRowModel|useReactTable|ColumnDef|Table<|Row<|Column<' \
  "$SOURCE" \
  --include='*.ts' \
  --include='*.tsx' || true

echo
echo "Inspection completed."
