
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FILE="$ROOT/packages/ui/src/hooks/use-table-url-state.ts"

cd "$ROOT"

if [[ ! -f "$FILE" ]]; then
  echo "ERROR: Hook not found: $FILE"
  exit 1
fi

python3 - "$FILE" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()

# Remove the effect/state imports introduced by the previous patch.
source = source.replace(
    "import { useEffect, useMemo, useState } from 'react'",
    "import { useMemo } from 'react'",
)
source = source.replace(
    "import { useMemo, useState } from 'react'",
    "import { useMemo } from 'react'",
)

# Column filters are derived directly from URL search.
old = """  const [columnFilters, setColumnFilters] =
    useState<ColumnFiltersState>(initialColumnFilters)

  // Keep local table state in sync when URL search params change externally.
  useEffect(() => {
    setColumnFilters(initialColumnFilters)
  }, [initialColumnFilters])
"""

if old not in source:
    raise SystemExit("ERROR: expected columnFilters state block not found")

source = source.replace(
    old,
    "  const columnFilters = initialColumnFilters\n",
    1,
)

# Global filter is also derived directly from URL search.
old = """  const [globalFilter, setGlobalFilter] = useState<string | undefined>(() => {
    if (!globalFilterEnabled) return undefined
    const raw = (search as SearchRecord)[globalFilterKey]
    return typeof raw === 'string' ? raw : ''
  })

  // Reflect browser navigation and external URL updates in the input state.
  useEffect(() => {
    if (!globalFilterEnabled) {
      setGlobalFilter(undefined)
      return
    }

    const raw = (search as SearchRecord)[globalFilterKey]
    setGlobalFilter(typeof raw === 'string' ? raw : '')
  }, [search, globalFilterEnabled, globalFilterKey])
"""

new = """  const globalFilter = globalFilterEnabled
    ? typeof (search as SearchRecord)[globalFilterKey] === 'string'
      ? ((search as SearchRecord)[globalFilterKey] as string)
      : ''
    : undefined
"""

if old not in source:
    raise SystemExit("ERROR: expected globalFilter state block not found")

source = source.replace(old, new, 1)

# Remove local state updates from the change handlers.
if "          setGlobalFilter(value)\n" not in source:
    raise SystemExit("ERROR: expected setGlobalFilter call not found")

source = source.replace("          setGlobalFilter(value)\n", "", 1)

if "    setColumnFilters(next)\n" not in source:
    raise SystemExit("ERROR: expected setColumnFilters call not found")

source = source.replace("    setColumnFilters(next)\n", "", 1)

path.write_text(source)
print(f"Patched: {path}")
PY

echo
echo "Running typecheck..."
pnpm --filter @kumo/ui typecheck

echo
echo "Running lint..."
pnpm --filter @kumo/ui lint

echo
echo "Table URL state synchronization patch completed."
