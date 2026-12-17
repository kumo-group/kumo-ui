
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/shadcn-admin-main/src/components/ui"
TARGET="$ROOT/packages/ui/src/components"

cd "$ROOT"

COMPONENTS=(
  badge
  button
  separator
  tooltip
  dropdown-menu
  select
  command
  popover
)

for name in "${COMPONENTS[@]}"; do
  echo
  echo "============================================================"
  echo "COMPONENT: $name"
  echo "============================================================"

  SOURCE="$UPSTREAM/$name.tsx"
  DEST="$TARGET/$name.tsx"

  if [[ -f "$SOURCE" ]]; then
    echo "[UPSTREAM] $SOURCE"
    echo "[KUMO] $DEST"

    if [[ -f "$DEST" ]]; then
      echo "[STATUS] Already migrated"
    else
      echo "[STATUS] Not migrated"
    fi

    echo
    echo "[IMPORTS]"
    grep -nE '^(import|export).*from ' "$SOURCE" || true
  else
    echo "[STATUS] Upstream source missing"
  fi
done

echo
echo "============================================================"
echo "TRANSITIVE UI IMPORTS"
echo "============================================================"

for name in "${COMPONENTS[@]}"; do
  SOURCE="$UPSTREAM/$name.tsx"
  [[ -f "$SOURCE" ]] || continue

  echo
  echo "[$name]"
  grep -nE "from ['\"](@/components/ui/|@/lib/)" "$SOURCE" || true
done

echo
echo "============================================================"
echo "KUMO CURRENT COMPONENTS"
echo "============================================================"

find "$TARGET" -maxdepth 1 -type f -name '*.tsx' -print | sort

echo
echo "Dependency inspection completed."
