cd /Users/cyclone/github/kumo-group/kumo-ui

if [ -e scripts/audit_button_lint.sh ]; then
  echo "脚本已存在，为避免覆盖，停止创建。"
  exit 1
fi

cat > scripts/audit_button_lint.sh <<'SCRIPT'
#!/usr/bin/env bash
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

{
  echo
  echo "========== BUTTON LINT AUDIT =========="
  date

  echo
  echo "===== FILE DIFFERENCES ====="
  diff -u \
    apps/registry-test/@/components/ui/button.tsx \
    apps/registry-test/src/components/ui/button.tsx || true

  echo
  echo "===== GIT TRACKING ====="
  git ls-files --stage -- \
    apps/registry-test/@/components/ui/button.tsx \
    apps/registry-test/src/components/ui/button.tsx

  echo
  echo "===== GIT STATUS ====="
  git status --short -- \
    apps/registry-test/@ \
    apps/registry-test/src/components/ui

  echo
  echo "===== ALL IMPORT REFERENCES ====="
  rg -n --hidden \
    --glob '!node_modules/**' \
    --glob '!dist/**' \
    '(@/components/ui/button|@/lib/utils|components/ui/button|buttonVariants)' \
    apps/registry-test || true

  echo
  echo "===== DIRECTORY CONFIGURATION ====="
  find apps/registry-test -maxdepth 3 \
    \( -name 'tsconfig*.json' -o -name 'vite.config.*' \
       -o -name 'eslint.config.*' -o -name '.eslintrc*' \
       -o -name 'components.json' \) -type f -print

  echo
  echo "===== ALIAS CONFIGURATION ====="
  rg -n --hidden \
    --glob 'tsconfig*.json' \
    --glob 'vite.config.*' \
    --glob 'eslint.config.*' \
    --glob '.eslintrc*' \
    '"@/"|@/|include|exclude|files|ignores|only-export-components' \
    apps/registry-test || true

  echo
  echo "===== ESLINT CONFIG FILES ====="
  find . -maxdepth 3 \
    \( -name 'eslint.config.*' -o -name '.eslintrc*' \) \
    -not -path '*/node_modules/*' -type f -print

  echo
  echo "===== BUTTON FILE HASHES ====="
  shasum -a 256 \
    apps/registry-test/@/components/ui/button.tsx \
    apps/registry-test/src/components/ui/button.tsx

  echo
  echo "========== END BUTTON LINT AUDIT =========="
} 2>&1 | tee -a "$ROOT/1.txt"
SCRIPT
