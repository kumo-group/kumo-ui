
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="$ROOT/shadcn-admin-main/src/components/data-table"
TARGET="$ROOT/packages/ui/src/components/data-table"

FILES=(
  bulk-actions.tsx
  column-header.tsx
  faceted-filter.tsx
  pagination.tsx
  toolbar.tsx
  view-options.tsx
  index.ts
)

cd "$ROOT"

echo "============================================================"
echo "1. Source and target status"
echo "============================================================"

for file in "${FILES[@]}"; do
  if [[ -f "$SOURCE/$file" ]]; then
    echo "[SOURCE OK] $file"
  else
    echo "[SOURCE MISSING] $file"
  fi

  if [[ -e "$TARGET/$file" ]]; then
    echo "[TARGET EXISTS] $file"
  else
    echo "[TARGET MISSING] $file"
  fi
done

echo
echo "============================================================"
echo "2. Full DataTable source"
echo "============================================================"

for file in "${FILES[@]}"; do
  if [[ -f "$SOURCE/$file" ]]; then
    echo
    echo "-------------------- $file --------------------"
    cat "$SOURCE/$file"
  fi
done

echo
echo "============================================================"
echo "3. External and internal imports"
echo "============================================================"

grep -nE '^[[:space:]]*import ' "$SOURCE"/*.tsx "$SOURCE"/*.ts 2>/dev/null || true

echo
echo "============================================================"
echo "4. Existing UI component inventory"
echo "============================================================"

find "$ROOT/packages/ui/src/components" \
  -maxdepth 1 -type f -name '*.tsx' -print | sort

echo
echo "============================================================"
echo "5. UI package dependencies"
echo "============================================================"

cat "$ROOT/packages/ui/package.json"
