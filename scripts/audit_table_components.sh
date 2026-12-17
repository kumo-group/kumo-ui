
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="$ROOT/shadcn-admin-main/src"
cd "$ROOT"

if [[ ! -d "$SOURCE" ]]; then
  echo "ERROR: upstream source not found: $SOURCE"
  exit 1
fi

echo "========== Table-related components =========="

find "$SOURCE/components" "$SOURCE/features" \
  -type f \( -name '*.tsx' -o -name '*.ts' \) \
  2>/dev/null |
  grep -Ei '(table|pagination|toolbar|filter|column)' |
  sort || true

echo
echo "========== Table component imports =========="

rg -n \
  "from ['\"].*(table|pagination|toolbar|filter|column)" \
  "$SOURCE/components" "$SOURCE/features" \
  -g '*.tsx' -g '*.ts' || true

echo
echo "========== TanStack Table usage =========="

rg -l \
  "@tanstack/react-table" \
  "$SOURCE/components" "$SOURCE/features" \
  -g '*.tsx' -g '*.ts' |
  sort || true

echo
echo "========== Table-related component declarations =========="

rg -n \
  "^(export )?(function|const) (.*Table|.*Pagination|.*Toolbar|.*Filter|.*Column)" \
  "$SOURCE/components" "$SOURCE/features" \
  -g '*.tsx' || true

echo
echo "========== Existing Kumo UI components =========="

find "$ROOT/packages/ui/src/components" \
  -maxdepth 2 -type f |
  sort

echo
echo "========== Existing Kumo UI hooks =========="

find "$ROOT/packages/ui/src/hooks" \
  -maxdepth 2 -type f |
  sort

echo
echo "Audit completed."
