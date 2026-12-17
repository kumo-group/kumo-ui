
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

COMPONENT = ROOT / "packages/ui/src/components/data-table/data-table.tsx"
INDEX = ROOT / "packages/ui/src/components/data-table/index.ts"
TEST = ROOT / "scripts/step3_data_table_test.mjs"

COMPONENT_SOURCE = r"""import type { ReactNode } from 'react'
import {
  flexRender,
  type Cell,
  type Header,
  type Row,
  type Table as TanStackTable,
} from '@tanstack/react-table'
import { cn } from '../../lib/utils'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../table'

export type DataTableProps<TData> = {
  table: TanStackTable<TData>
  className?: string
  tableClassName?: string
  emptyMessage?: ReactNode
  renderToolbar?: (table: TanStackTable<TData>) => ReactNode
  renderBulkActions?: (table: TanStackTable<TData>) => ReactNode
  renderPagination?: (table: TanStackTable<TData>) => ReactNode
  rowClassName?: (row: Row<TData>) => string | undefined
  headerClassName?: (
    header: Header<TData, unknown>
  ) => string | undefined
  cellClassName?: (
    cell: Cell<TData, unknown>
  ) => string | undefined
}

export function DataTable<TData>({
  table,
  className,
  tableClassName,
  emptyMessage = 'No results.',
  renderToolbar,
  renderBulkActions,
  renderPagination,
  rowClassName,
  headerClassName,
  cellClassName,
}: DataTableProps<TData>) {
  const rows = table.getRowModel().rows
  const columnCount = Math.max(table.getVisibleLeafColumns().length, 1)

  return (
    <div className={cn('space-y-4', className)}>
      {renderToolbar?.(table)}

      {renderBulkActions?.(table)}

      <Table className={tableClassName}>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <TableHead
                  key={header.id}
                  className={headerClassName?.(header)}
                >
                  {header.isPlaceholder
                    ? null
                    : flexRender(
                        header.column.columnDef.header,
                        header.getContext()
                      )}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>

        <TableBody>
          {rows.length > 0 ? (
            rows.map((row) => (
              <TableRow
                key={row.id}
                data-state={row.getIsSelected() ? 'selected' : undefined}
                className={rowClassName?.(row)}
              >
                {row.getVisibleCells().map((cell) => (
                  <TableCell
                    key={cell.id}
                    className={cellClassName?.(cell)}
                  >
                    {flexRender(
                      cell.column.columnDef.cell,
                      cell.getContext()
                    )}
                  </TableCell>
                ))}
              </TableRow>
            ))
          ) : (
            <TableRow>
              <TableCell
                colSpan={columnCount}
                className='h-24 text-center'
              >
                {emptyMessage}
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>

      {renderPagination?.(table)}
    </div>
  )
}
"""

TEST_SOURCE = r"""import assert from 'node:assert/strict'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { useTableUrlState } from '../packages/ui/dist/hooks/use-table-url-state.js'

function renderHook(params) {
  let result

  function Probe() {
    result = useTableUrlState(params)
    return null
  }

  renderToStaticMarkup(createElement(Probe))
  return result
}

function applyNavigation(navigation, previous) {
  assert.ok(navigation)
  assert.equal(typeof navigation.search, 'function')
  return navigation.search(previous)
}

// 1. URL pagination parsing and defaults.
{
  const result = renderHook({
    search: { page: 3, pageSize: 20 },
    navigate() {},
  })

  assert.deepEqual(result.pagination, {
    pageIndex: 2,
    pageSize: 20,
  })
}

// 2. Invalid URL pagination values fall back to defaults.
{
  const result = renderHook({
    search: { page: -1, pageSize: 0 },
    navigate() {},
  })

  assert.deepEqual(result.pagination, {
    pageIndex: 0,
    pageSize: 10,
  })
}

// 3. Global filter reads URL state and writes trimmed values.
{
  let navigation

  const result = renderHook({
    search: { page: 4, filter: 'steel' },
    navigate(value) {
      navigation = value
    },
  })

  assert.equal(result.globalFilter, 'steel')

  result.onGlobalFilterChange('  kumo  ')

  const next = applyNavigation(navigation, {
    page: 4,
    filter: 'steel',
  })

  assert.equal(next.page, undefined)
  assert.equal(next.filter, 'kumo')
}

// 4. Pagination updates URL and removes default values.
{
  let navigation

  const result = renderHook({
    search: { page: 2, pageSize: 20 },
    navigate(value) {
      navigation = value
    },
  })

  result.onPaginationChange({
    pageIndex: 0,
    pageSize: 10,
  })

  const next = applyNavigation(navigation, {
    page: 2,
    pageSize: 20,
  })

  assert.equal(next.page, undefined)
  assert.equal(next.pageSize, undefined)
}

// 5. Column filters deserialize URL values.
{
  const result = renderHook({
    search: {
      status: ['active', 'pending'],
      username: 'alice',
    },
    navigate() {},
    columnFilters: [
      {
        columnId: 'status',
        searchKey: 'status',
        type: 'array',
      },
      {
        columnId: 'username',
        searchKey: 'username',
        type: 'string',
      },
    ],
  })

  assert.deepEqual(result.columnFilters, [
    { id: 'status', value: ['active', 'pending'] },
    { id: 'username', value: 'alice' },
  ])
}

// 6. Column filter updates serialize values and reset pagination.
{
  let navigation

  const result = renderHook({
    search: {
      page: 5,
      status: ['active'],
      username: 'alice',
    },
    navigate(value) {
      navigation = value
    },
    columnFilters: [
      {
        columnId: 'status',
        searchKey: 'status',
        type: 'array',
      },
      {
        columnId: 'username',
        searchKey: 'username',
        type: 'string',
      },
    ],
  })

  result.onColumnFiltersChange([
    { id: 'status', value: ['pending'] },
    { id: 'username', value: 'bob' },
  ])

  const next = applyNavigation(navigation, {
    page: 5,
    status: ['active'],
    username: 'alice',
  })

  assert.equal(next.page, undefined)
  assert.deepEqual(next.status, ['pending'])
  assert.equal(next.username, 'bob')
}

// 7. Out-of-range pages use replace navigation.
{
  let navigation

  const result = renderHook({
    search: { page: 8 },
    navigate(value) {
      navigation = value
    },
  })

  result.ensurePageInRange(3)

  assert.equal(navigation.replace, true)

  const next = applyNavigation(navigation, { page: 8 })
  assert.equal(next.page, undefined)
}

// 8. Explicit last-page correction.
{
  let navigation

  const result = renderHook({
    search: { page: 8 },
    navigate(value) {
      navigation = value
    },
  })

  result.ensurePageInRange(3, { resetTo: 'last' })

  const next = applyNavigation(navigation, { page: 8 })
  assert.equal(next.page, 3)
}

// 9. Simulate browser back/forward by rendering with another URL state.
{
  const first = renderHook({
    search: { page: 2, pageSize: 20, filter: 'first' },
    navigate() {},
  })

  const restored = renderHook({
    search: { page: 1, pageSize: 10, filter: 'restored' },
    navigate() {},
  })

  assert.equal(first.globalFilter, 'first')
  assert.equal(restored.globalFilter, 'restored')
  assert.equal(restored.pagination.pageIndex, 0)
  assert.equal(restored.pagination.pageSize, 10)
}

console.log('URL Hook tests passed (9 groups).')
"""

def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def run(command):
    log("\n$ " + " ".join(command))
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    output = result.stdout or ""
    print(output, end="")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(output)
        if output and not output.endswith("\n"):
            f.write("\n")
        f.write(f"[exit code: {result.returncode}]\n")
    if result.returncode:
        raise RuntimeError(f"Command failed: {' '.join(command)}")

def write_new_file(path, content):
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if existing != content:
            raise RuntimeError(
                f"Refusing to overwrite existing file: {path}"
            )
        log(f"Already exists and matches: {path.relative_to(ROOT)}")
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    log(f"Created: {path.relative_to(ROOT)}")

def main():
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            "\n\n===== Kumo UI Step 3: DataTable "
            + datetime.now().isoformat(timespec="seconds")
            + " =====\n"
        )

    if not (ROOT / "pnpm-workspace.yaml").exists():
        raise RuntimeError(f"Not a pnpm workspace: {ROOT}")

    branch = subprocess.check_output(
        ["git", "branch", "--show-current"],
        cwd=ROOT,
        text=True,
    ).strip()

    log(f"Repository: {ROOT}")
    log(f"Branch: {branch}")

    if branch != "feat/sidebar-primitives":
        raise RuntimeError(
            "Wrong branch. Expected feat/sidebar-primitives."
        )

    if not COMPONENT.exists():
        write_new_file(COMPONENT, COMPONENT_SOURCE)
    else:
        existing = COMPONENT.read_text(encoding="utf-8")
        if existing != COMPONENT_SOURCE:
            raise RuntimeError(
                "data-table.tsx already exists with different content; "
                "refusing to overwrite."
            )

    index_source = INDEX.read_text(encoding="utf-8")
    export_line = "export { DataTable } from './data-table'"

    if export_line not in index_source:
        INDEX.write_text(
            index_source.rstrip() + "\n" + export_line + "\n",
            encoding="utf-8",
        )
        log("Added DataTable public export.")
    else:
        log("DataTable public export already exists.")

    write_new_file(TEST, TEST_SOURCE)

    # Confirm the existing workspace provides the SSR test runtime.
    run([
        "node",
        "--input-type=module",
        "-e",
        "await import('react'); await import('react-dom/server'); "
        "console.log('React SSR runtime available')",
    ])

    run(["pnpm", "--filter", "@kumo-group/ui", "typecheck"])
    run(["pnpm", "--filter", "@kumo-group/ui", "build"])
    run(["node", "scripts/step3_data_table_test.mjs"])

    run([
        "git",
        "diff",
        "--check",
    ])
    run([
        "git",
        "status",
        "--short",
    ])
    run([
        "git",
        "diff",
        "--",
        "packages/ui/src/components/data-table",
        "packages/ui/src/hooks/use-table-url-state.ts",
    ])

    log("\nStep 3 implementation and verification completed.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"\nERROR: {exc}")
        sys.exit(1)
