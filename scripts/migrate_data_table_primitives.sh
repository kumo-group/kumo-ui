
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/shadcn-admin-main/src/components/ui"
TARGET="$ROOT/packages/ui/src/components"

cd "$ROOT"

COMPONENTS=(
  badge
  separator
  tooltip
  dropdown-menu
  select
  command
  popover
  dialog
)

echo "============================================================"
echo "1. Preflight"
echo "============================================================"

for name in "${COMPONENTS[@]}"; do
  source="$UPSTREAM/$name.tsx"
  dest="$TARGET/$name.tsx"

  if [[ ! -f "$source" ]]; then
    echo "[ERROR] Source missing: $source"
    exit 1
  fi

  if [[ -e "$dest" ]]; then
    echo "[ERROR] Target already exists; refusing to overwrite: $dest"
    exit 1
  fi

  echo "[OK] $name"
done

echo
echo "============================================================"
echo "2. Install direct dependencies"
echo "============================================================"

pnpm add --filter @kumo/ui \
  @radix-ui/react-slot \
  @radix-ui/react-separator \
  @radix-ui/react-tooltip \
  @radix-ui/react-dropdown-menu \
  @radix-ui/react-select \
  @radix-ui/react-popover \
  @radix-ui/react-dialog \
  cmdk

echo
echo "============================================================"
echo "3. Migrate components"
echo "============================================================"

mkdir -p "$TARGET"

for name in "${COMPONENTS[@]}"; do
  source="$UPSTREAM/$name.tsx"
  dest="$TARGET/$name.tsx"

  # Rewrite upstream aliases to package-local relative imports.
  sed \
    -e 's#@/lib/utils#../lib/utils#g' \
    -e 's#@/components/ui/dialog#./dialog#g' \
    "$source" > "$dest"

  echo "[MIGRATED] $name.tsx"
done

echo
echo "============================================================"
echo "4. Typecheck"
echo "============================================================"

pnpm --filter @kumo/ui typecheck

echo
echo "============================================================"
echo "5. Lint"
echo "============================================================"

pnpm --filter @kumo/ui lint

echo
echo "============================================================"
echo "Migration completed"
echo "============================================================"
