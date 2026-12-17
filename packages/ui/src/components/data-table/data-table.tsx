import type { ReactNode } from 'react'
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
  tableContainerClassName?: string
  headerRowClassName?: string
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
  tableContainerClassName,
  headerRowClassName,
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

      <div className={cn('overflow-hidden rounded-md border', tableContainerClassName)}>
        <Table className={tableClassName}>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow
              key={headerGroup.id}
              className={headerRowClassName}
            >
              {headerGroup.headers.map((header) => (
                <TableHead
                  key={header.id}
                  colSpan={header.colSpan}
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
      </div>

      {renderPagination?.(table)}
      {renderBulkActions?.(table)}
    </div>
  )
}
