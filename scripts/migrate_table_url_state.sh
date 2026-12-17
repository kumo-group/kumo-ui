
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="$ROOT/shadcn-admin-main/src/hooks/use-table-url-state.ts"
TARGET="$ROOT/packages/ui/src/hooks/use-table-url-state.ts"

cd "$ROOT"

if [[ ! -f "$SOURCE" ]]; then
  echo "ERROR: upstream source not found: $SOURCE"
  exit 1
fi

if [[ ! -d "$ROOT/packages/ui/src/hooks" ]]; then
  echo "ERROR: target hooks directory not found"
  exit 1
fi

if [[ -e "$TARGET" ]]; then
  echo "ERROR: target already exists: $TARGET"
  echo "Refusing to overwrite."
  exit 1
fi

# Copy upstream implementation without changing its behavior.
cp "$SOURCE" "$TARGET"

# Ensure TanStack Table is declared as a direct dependency.
if ! node -e "
const p = require('./packages/ui/package.json')
process.exit(
  p.dependencies?.['@tanstack/react-table'] ||
  p.devDependencies?.['@tanstack/react-table'] ? 0 : 1
)"; then
  pnpm add --filter @kumo/ui @tanstack/react-table
fi

echo
echo "Migrated: packages/ui/src/hooks/use-table-url-state.ts"
echo "Dependency: @tanstack/react-table"
echo
echo "No business components or upstream files were changed."
