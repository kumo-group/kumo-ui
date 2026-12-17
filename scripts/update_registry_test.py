
#!/usr/bin/env python3

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "apps/registry-test/src/App.tsx"

SOURCE = r'''import * as React from 'react'
import {
  flexRender,
  getCoreRowModel,
  getFacetedRowModel,
  getFacetedUniqueValues,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type RowSelectionState,
  type SortingState,
  type VisibilityState,
} from '@tanstack/react-table'

import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarTrigger,
} from '@kumo-group/ui/components/sidebar'

import { Button } from '@kumo-group/ui/components/button'

import {
  DataTableBulkActions,
  DataTableColumnHeader,
  DataTableFacetedFilter,
  DataTablePagination,
  DataTableToolbar,
  DataTableViewOptions,
} from '@kumo-group/ui/components/data-table'

type User = {
  id: string
  name: string
  email: string
  role: string
  status: string
}

const initialData: User[] = [
  { id: 'U001', name: 'Alice Chen', email: 'alice@example.com', role: 'Admin', status: 'Active' },
  { id: 'U002', name: 'Bob Wang', email: 'bob@example.com', role: 'Member', status: 'Active' },
  { id: 'U003', name: 'Carol Liu', email: 'carol@example.com', role: 'Editor', status: 'Pending' },
  { id: 'U004', name: 'David Zhang', email: 'david@example.com', role: 'Member', status: 'Inactive' },
  { id: 'U005', name: 'Eva Li', email: 'eva@example.com', role: 'Admin', status: 'Active' },
  { id: 'U006', name: 'Frank Wu', email: 'frank@example.com', role: 'Editor', status: 'Pending' },
  { id: 'U007', name: 'Grace Zhao', email: 'grace@example.com', role: 'Member', status: 'Active' },
  { id: 'U008', name: 'Henry Sun', email: 'henry@example.com', role: 'Member', status: 'Inactive' },
  { id: 'U009', name: 'Ivy Zhou', email: 'ivy@example.com', role: 'Editor', status: 'Active' },
  { id: 'U010', name: 'Jack Hu', email: 'jack@example.com', role: 'Member', status: 'Pending' },
  { id: 'U011', name: 'Kevin Ma', email: 'kevin@example.com', role: 'Admin', status: 'Active' },
  { id: 'U012', name: 'Linda He', email: 'linda@example.com', role: 'Member', status: 'Inactive' },
]

const columns: ColumnDef<User>[] = [
  {
    id: 'select',
    header: ({ table }) => (
      <input
        type="checkbox"
        aria-label="Select all rows"
        checked={table.getIsAllPageRowsSelected()}
        ref={(element) => {
          if (element) {
            element.indeterminate =
              table.getIsSomePageRowsSelected() &&
              !table.getIsAllPageRowsSelected()
          }
        }}
        onChange={(event) =>
          table.toggleAllPageRowsSelected(event.target.checked)
        }
      />
    ),
    cell: ({ row }) => (
      <input
        type="checkbox"
        aria-label={`Select ${row.original.name}`}
        checked={row.getIsSelected()}
        onChange={(event) => row.toggleSelected(event.target.checked)}
      />
    ),
    enableSorting: false,
    enableHiding: false,
  },
  {
    accessorKey: 'id',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="ID" />
    ),
    cell: ({ row }) => (
      <span className="font-mono text-xs">{row.original.id}</span>
    ),
  },
  {
    accessorKey: 'name',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Name" />
    ),
  },
  {
    accessorKey: 'email',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Email" />
    ),
  },
  {
    accessorKey: 'role',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Role" />
    ),
  },
  {
    accessorKey: 'status',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Status" />
    ),
    cell: ({ row }) => {
      const status = row.original.status
      return (
        <span className="inline-flex rounded-full border px-2 py-1 text-xs">
          {status}
        </span>
      )
    },
    filterFn: (row, id, value: string[]) => value.includes(row.getValue(id)),
  },
]

function DataTableDemo() {
  const [data, setData] = React.useState(initialData)
  const [sorting, setSorting] = React.useState<SortingState>([])
  const [rowSelection, setRowSelection] =
    React.useState<RowSelectionState>({})
  const [columnVisibility, setColumnVisibility] =
    React.useState<VisibilityState>({})

  const table = useReactTable({
    data,
    columns,
    state: {
      sorting,
      rowSelection,
      columnVisibility,
    },
    enableRowSelection: true,
    onSortingChange: setSorting,
    onRowSelectionChange: setRowSelection,
    onColumnVisibilityChange: setColumnVisibility,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getFacetedRowModel: getFacetedRowModel(),
    getFacetedUniqueValues: getFacetedUniqueValues(),
  })

  const resetData = () => {
    setData(initialData)
    table.resetRowSelection()
    table.resetColumnFilters()
    table.setGlobalFilter('')
    table.resetSorting()
  }

  return (
    <div className="space-y-4">
      <DataTableToolbar
        table={table}
        searchPlaceholder="Search users..."
        searchKey="name"
        filters={[
          {
            columnId: 'status',
            title: 'Status',
            options: [
              { label: 'Active', value: 'Active' },
              { label: 'Pending', value: 'Pending' },
              { label: 'Inactive', value: 'Inactive' },
            ],
          },
        ]}
      />

      <DataTableBulkActions table={table} entityName="user">
        <Button
          size="sm"
          onClick={() => {
            const count = table.getFilteredSelectedRowModel().rows.length
            window.alert(`${count} user(s) selected`)
            table.resetRowSelection()
          }}
        >
          Confirm selection
        </Button>
      </DataTableBulkActions>

      <div className="overflow-x-auto rounded-md border">
        <table className="w-full text-sm">
          <thead className="bg-muted/50">
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id} className="border-b">
                {group.headers.map((header) => (
                  <th
                    key={header.id}
                    className="h-11 px-4 text-left font-medium"
                  >
                    {header.isPlaceholder
                      ? null
                      : flexRender(
                          header.column.columnDef.header,
                          header.getContext(),
                        )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.length ? (
              table.getRowModel().rows.map((row) => (
                <tr
                  key={row.id}
                  data-state={row.getIsSelected() ? 'selected' : undefined}
                  className="border-b transition-colors hover:bg-muted/50 data-[state=selected]:bg-muted"
                >
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} className="px-4 py-3">
                      {flexRender(
                        cell.column.columnDef.cell,
                        cell.getContext(),
                      )}
                    </td>
                  ))}
                </tr>
              ))
            ) : (
              <tr>
                <td
                  colSpan={columns.length}
                  className="h-24 text-center text-muted-foreground"
                >
                  No results.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">
          {table.getFilteredSelectedRowModel().rows.length} of{' '}
          {table.getFilteredRowModel().rows.length} row(s) selected.
        </p>
        <DataTablePagination table={table} />
      </div>

      <div className="flex flex-wrap gap-2">
        <DataTableFacetedFilter
          column={table.getColumn('status')}
          title="Status filter"
          options={[
            { label: 'Active', value: 'Active' },
            { label: 'Pending', value: 'Pending' },
            { label: 'Inactive', value: 'Inactive' },
          ]}
        />
        <DataTableViewOptions table={table} />
        <Button variant="outline" size="sm" onClick={resetData}>
          Reset table
        </Button>
      </div>
    </div>
  )
}

function App() {
  const [activeSection, setActiveSection] = React.useState('buttons')
  const [lastClicked, setLastClicked] = React.useState('None')

  return (
    <SidebarProvider defaultOpen>
      <Sidebar>
        <SidebarHeader>
          <div className="px-3 py-3 font-semibold">
            Kumo UI Consumer
          </div>
        </SidebarHeader>

        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupLabel>Components</SidebarGroupLabel>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={activeSection === 'buttons'}
                  onClick={() => setActiveSection('buttons')}
                >
                  Button
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={activeSection === 'datatable'}
                  onClick={() => setActiveSection('datatable')}
                >
                  Data Table
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroup>
        </SidebarContent>
      </Sidebar>

      <SidebarInset className="min-w-0">
        <header className="flex h-14 shrink-0 items-center gap-3 border-b px-6">
          <SidebarTrigger />
          <span className="font-semibold">独立消费者测试</span>
        </header>

        <main className="min-w-0 space-y-8 p-6 md:p-8">
          {activeSection === 'buttons' ? (
            <>
              <section className="space-y-4">
                <div>
                  <h1 className="text-2xl font-bold">Button</h1>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Click each variant to verify its interaction.
                  </p>
                </div>

                <div className="flex flex-wrap gap-3">
                  {(
                    [
                      'default',
                      'outline',
                      'secondary',
                      'destructive',
                      'ghost',
                    ] as const
                  ).map((variant) => (
                    <Button
                      key={variant}
                      variant={variant}
                      onClick={() => setLastClicked(variant)}
                    >
                      {variant}
                    </Button>
                  ))}
                </div>

                <p className="text-sm text-muted-foreground">
                  Last clicked: <strong>{lastClicked}</strong>
                </p>
              </section>

              <section className="space-y-3">
                <h2 className="text-lg font-semibold">Button sizes</h2>
                <div className="flex flex-wrap items-center gap-3">
                  <Button size="sm" onClick={() => setLastClicked('small')}>
                    Small
                  </Button>
                  <Button size="default" onClick={() => setLastClicked('default size')}>
                    Default
                  </Button>
                  <Button size="lg" onClick={() => setLastClicked('large')}>
                    Large
                  </Button>
                </div>
              </section>
            </>
          ) : (
            <section className="space-y-5">
              <div>
                <h1 className="text-2xl font-bold">Data Table</h1>
                <p className="mt-1 text-sm text-muted-foreground">
                  Sorting, filtering, selection, column visibility and pagination.
                </p>
              </div>
              <DataTableDemo />
            </section>
          )}
        </main>
      </SidebarInset>
    </SidebarProvider>
  )
}

export default App
'''

def main():
    if not TARGET.parent.is_dir():
        print(f"ERROR: directory not found: {TARGET.parent}")
        return 1

    if TARGET.exists():
        backup = TARGET.with_suffix(".tsx.bak")
        backup.write_text(TARGET.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"Backup: {backup}")

    TARGET.write_text(SOURCE, encoding="utf-8")
    print(f"Updated: {TARGET}")
    print("Only App.tsx was changed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
