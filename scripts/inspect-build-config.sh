
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "========== ROOT =========="
pwd

show() {
  local file="$1"
  if [[ -f "$file" ]]; then
    echo
    echo "========== $file =========="
    cat "$file"
  fi
}

show package.json
show pnpm-workspace.yaml
show tsconfig.json
show tsconfig.base.json
show vite.config.ts
show vite.config.js

echo
echo "========== PACKAGE FILES =========="

find packages -maxdepth 4 -type f \
  \( -name 'package.json' \
  -o -name 'tsconfig.json' \
  -o -name 'vite.config.ts' \
  -o -name 'vite.config.js' \
  -o -name 'globals.css' \
  -o -name 'index.css' \
  -o -name 'index.ts' \
  -o -name 'index.tsx' \) \
  | sort | while IFS= read -r file; do
    show "$file"
  done

echo
echo "========== UI PACKAGE IMPORTS =========="

rg -n \
  '@kumo/ui/src|@kumo/ui/components|@kumo/ui/globals|@kumo/theme|packages/ui/src' \
  apps packages \
  --glob '*.{ts,tsx,js,jsx,json,css}' \
  --glob '!**/node_modules/**' \
  --glob '!**/dist/**' || true

echo
echo "========== BUILD DEPENDENCIES =========="

pnpm list -r --depth -1 2>/dev/null || true

echo
echo "========== DONE =========="
