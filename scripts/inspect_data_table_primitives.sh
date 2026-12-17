
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/shadcn-admin-main/src/components/ui"
PACKAGE="$ROOT/packages/ui/package.json"

cd "$ROOT"

for name in badge separator tooltip dropdown-menu select command popover dialog; do
  file="$UPSTREAM/$name.tsx"
  echo
  echo "============================================================"
  echo "SOURCE: $name"
  echo "============================================================"

  if [[ -f "$file" ]]; then
    cat "$file"
  else
    echo "[MISSING] $file"
  fi
done

echo
echo "============================================================"
echo "PACKAGES UI PACKAGE.JSON"
echo "============================================================"
cat "$PACKAGE"

echo
echo "============================================================"
echo "ROOT PACKAGE MANAGER"
echo "============================================================"
for file in pnpm-workspace.yaml pnpm-lock.yaml package.json; do
  if [[ -f "$ROOT/$file" ]]; then
    echo "[FOUND] $file"
  fi
done
