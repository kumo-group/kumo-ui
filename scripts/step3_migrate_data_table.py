from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

TARGETS = {
    "datatable": ROOT / "packages/ui/src/components/data-table/data-table.tsx",
    "tasks": ROOT / "shadcn-admin-main/src/features/tasks/components/tasks-table.tsx",
    "users": ROOT / "shadcn-admin-main/src/features/users/components/users-table.tsx",
    "exports": ROOT / "shadcn-admin-main/src/components/data-table/index.ts",
}


def emit(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message.rstrip() + "\n")


def git(*args):
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout


def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one match, found {count}"
        )
    return source.replace(old, new, 1)


def migrate_datatable(source):
    source = replace_once(
        source,
        "  tableClassName?: string\n",
        (
            "  tableClassName?: string\n"
            "  tableContainerClassName?: string\n"
            "  headerRowClassName?: string\n"
        ),
        "DataTable props",
    )

    source = replace_once(
        source,
        "  renderBulkActions,\n  renderPagination,\n",
        "  renderBulkActions,\n  renderPagination,\n",
        "DataTable slots",
    )

    source = replace_once(
        source,
        "  tableClassName,\n  emptyMessage = 'No results.',\n",
        (
            "  tableClassName,\n"
            "  tableContainerClassName,\n"
            "  headerRowClassName,\n"
            "  emptyMessage = 'No results.',\n"
        ),
        "DataTable destructuring",
    )

    source = replace_once(
        source,
        """      {renderBulkActions?.(table)}

      <Table className={tableClassName}>""",
        """      <div className={cn('overflow-hidden rounded-md border', tableContainerClassName)}>
        <Table className={tableClassName}>""",
        "DataTable table wrapper",
    )

    source = replace_once(
        source,
        """            <TableRow key={headerGroup.id}>""",
        """            <TableRow
              key={headerGroup.id}
              className={headerRowClassName}
            >""",
        "DataTable header row",
    )

    source = replace_once(
        source,
        """                <TableHead
                  key={header.id}
                  className={headerClassName?.(header)}
                >""",
        """                <TableHead
                  key={header.id}
                  colSpan={header.colSpan}
                  className={headerClassName?.(header)}
                >""",
        "DataTable header cell",
    )

    source = replace_once(
        source,
        """      </Table>

      {renderPagination?.(table)}""",
        """        </Table>
      </div>

      {renderPagination?.(table)}
      {renderBulkActions?.(table)}""",
        "DataTable slot order",
    )

    return source


def replace_table_body(source, replacement, label):
    start = source.find("      <DataTableToolbar\n")
    end_marker = "      <DataTableBulkActions table={table} />"
    end = source.find(end_marker, start)

    if start < 0 or end < 0:
        raise RuntimeError(f"{label}: table JSX block not found")

    end += len(end_marker)
    return source[:start] + replacement.rstrip() + source[end:]


def migrate_tasks(source):
    source = replace_once(
        source,
        "  flexRender,\n",
        "",
        "Tasks flexRender import",
    )

    source = replace_once(
        source,
        """import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { DataTablePagination, DataTableToolbar } from '@/components/data-table'""",
        """import {
  DataTable,
  DataTablePagination,
  DataTableToolbar,
} from '@/components/data-table'""",
        "Tasks table imports",
    )

    replacement = """      <DataTable
        table={table}
        tableClassName='min-w-xl'
        tableContainerClassName='overflow-hidden rounded-md border'
        emptyMessage='No results.'
        renderToolbar={(table) => (
          <DataTableToolbar
            table={table}
            searchPlaceholder='Filter by title or ID...'
            filters={[
              {
                columnId: 'status',
                title: 'Status',
                options: statuses,
              },
              {
                columnId: 'priority',
                title: 'Priority',
                options: priorities,
              },
            ]}
          />
        )}
        renderPagination={(table) => (
          <DataTablePagination table={table} className='mt-auto' />
        )}
        renderBulkActions={(table) => (
          <DataTableBulkActions table={table} />
        )}
        headerClassName={(header) =>
          cn(
            header.column.columnDef.meta?.className,
            header.column.columnDef.meta?.thClassName
          )
        }
        cellClassName={(cell) =>
          cn(
            cell.column.columnDef.meta?.className,
            cell.column.columnDef.meta?.tdClassName
          )
        }
      />"""

    source = replace_table_body(source, replacement, "TasksTable")
    return source


def migrate_users(source):
    source = replace_once(
        source,
        "  flexRender,\n",
        "",
        "Users flexRender import",
    )

    source = replace_once(
        source,
        """import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { DataTablePagination, DataTableToolbar } from '@/components/data-table'""",
        """import {
  DataTable,
  DataTablePagination,
  DataTableToolbar,
} from '@/components/data-table'""",
        "Users table imports",
    )

    replacement = """      <DataTable
        table={table}
        tableContainerClassName='overflow-hidden rounded-md border'
        headerRowClassName='group/row'
        rowClassName={() => 'group/row'}
        emptyMessage='No results.'
        renderToolbar={(table) => (
          <DataTableToolbar
            table={table}
            searchPlaceholder='Filter users...'
            searchKey='username'
            filters={[
              {
                columnId: 'status',
                title: 'Status',
                options: [
                  { label: 'Active', value: 'active' },
                  { label: 'Inactive', value: 'inactive' },
                  { label: 'Invited', value: 'invited' },
                  { label: 'Suspended', value: 'suspended' },
                ],
              },
              {
                columnId: 'role',
                title: 'Role',
                options: roles.map((role) => ({ ...role })),
              },
            ]}
          />
        )}
        renderPagination={(table) => (
          <DataTablePagination table={table} className='mt-auto' />
        )}
        renderBulkActions={(table) => (
          <DataTableBulkActions table={table} />
        )}
        headerClassName={(header) =>
          cn(
            'bg-background group-hover/row:bg-muted group-data-[state=selected]/row:bg-muted',
            header.column.columnDef.meta?.className,
            header.column.columnDef.meta?.thClassName
          )
        }
        cellClassName={(cell) =>
          cn(
            'bg-background group-hover/row:bg-muted group-data-[state=selected]/row:bg-muted',
            cell.column.columnDef.meta?.className,
            cell.column.columnDef.meta?.tdClassName
          )
        }
      />"""

    source = replace_table_body(source, replacement, "UsersTable")
    return source


def main():
    branch = git("branch", "--show-current").strip()
    if branch != "feat/sidebar-primitives":
        raise RuntimeError(f"Wrong branch: {branch}")

    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            "\n===== Step 3 DataTable migration "
            + datetime.now().isoformat(timespec="seconds")
            + " =====\n"
        )

    emit(f"Branch: {branch}")

    missing = [
        str(path.relative_to(ROOT))
        for path in TARGETS.values()
        if not path.is_file()
    ]
    if missing:
        raise RuntimeError("Missing target files:\n" + "\n".join(missing))

    originals = {
        key: path.read_text(encoding="utf-8")
        for key, path in TARGETS.items()
    }

    # Build every replacement in memory first. No file is written
    # until all source anchors have passed validation.
    updated = {
        "datatable": migrate_datatable(originals["datatable"]),
        "tasks": migrate_tasks(originals["tasks"]),
        "users": migrate_users(originals["users"]),
        "exports": replace_once(
            originals["exports"],
            "export { DataTablePagination } from './pagination'\n",
            (
                "export { DataTable } from './data-table'\n"
                "export { DataTablePagination } from './pagination'\n"
            ),
            "shadcn-admin DataTable export",
        ),
    }

    # Prevent accidental repeated execution.
    for key, content in updated.items():
        if content == originals[key]:
            raise RuntimeError(f"No changes generated for {key}")

    for key, path in TARGETS.items():
        path.write_text(updated[key], encoding="utf-8")
        emit(f"Updated: {path.relative_to(ROOT)}")

    emit("\n===== Verification =====")

    for key, path in TARGETS.items():
        current = path.read_text(encoding="utf-8")
        if current != updated[key]:
            raise RuntimeError(f"Write verification failed: {key}")
        emit(f"OK: {path.relative_to(ROOT)}")

    emit("\n===== Git diff check (excluding 1.txt) =====")
    check = subprocess.run(
        ["git", "diff", "--check", "--", ".", ":(exclude)1.txt"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    emit(check.stdout.rstrip())
    emit(f"exit code: {check.returncode}")

    if check.returncode:
        raise RuntimeError("git diff --check failed")

    emit("\n===== Git status =====")
    emit(git("status", "--short").rstrip())

    emit("\n===== Diff stat =====")
    emit(git("diff", "--stat").rstrip())

    emit("\nMigration script completed. No commit or staging performed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit(f"ERROR: {exc}")
        sys.exit(1)