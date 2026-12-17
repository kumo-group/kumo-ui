
#!/usr/bin/env python3
from pathlib import Path
import json
import re
import subprocess
import sys
import textwrap

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "apps/registry-test/src/App.tsx"
APP_PACKAGE = ROOT / "apps/registry-test/package.json"
LOG = ROOT / "1.txt"


def finish(logs, code=0):
    content = "\n".join(logs) + "\n"
    LOG.write_text(content, encoding="utf-8")
    print(content, end="")
    print(f"日志：{LOG}")
    sys.exit(code)


def add_datatable_import(source):
    pattern = re.compile(
        r"import\s*\{(?P<names>[^}]+)\}\s*"
        r"from\s*(['\"])@kumo-group/ui/components/data-table\2",
        re.S,
    )
    matches = list(pattern.finditer(source))

    if len(matches) != 1:
        raise ValueError(
            f"DataTable 导入块数量不是 1，而是 {len(matches)}"
        )

    match = matches[0]
    names = match.group("names")

    if re.search(r"(?<![\w$])DataTable(?![\w$])", names):
        return source

    updated_names = "DataTable,\n" + names
    return source[:match.start("names")] + updated_names + source[match.end("names"):]


def remove_flex_render_import(source):
    pattern = re.compile(r"^[ \t]*flexRender,\s*\n", re.M)
    updated, count = pattern.subn("", source)

    if count > 1:
        raise ValueError("flexRender 导入出现多处，拒绝自动修改")

    return updated


def replace_manual_table(source):
    # 已经接入通用 DataTable 时不重复替换。
    if re.search(r"<DataTable\b", source):
        return source

    start_matches = list(re.finditer(
        r"^(?P<indent>[ \t]*)<DataTableToolbar\b",
        source,
        re.M,
    ))

    if len(start_matches) != 1:
        raise ValueError(
            f"DataTableToolbar 起点数量不是 1，而是 {len(start_matches)}"
        )

    start_match = start_matches[0]
    start = start_match.start()
    indent = start_match.group("indent")

    # Reset table 是原辅助操作区的唯一结束锚点。
    reset_pos = source.find("Reset table", start)
    if reset_pos < 0:
        raise ValueError("找不到 Reset table 操作")

    button_end = source.find("</Button>", reset_pos)
    if button_end < 0:
        raise ValueError("找不到 Reset table 对应的 Button 结束标签")

    div_end = source.find("</div>", button_end)
    if div_end < 0:
        raise ValueError("找不到 Reset table 操作区的结束 div")

    end = div_end + len("</div>")

    # 确认替换范围内确实是原来的手工表格结构。
    old_region = source[start:end]
    required_old = [
        "<DataTableToolbar",
        "<table",
        "flexRender(",
        "DataTablePagination",
        "DataTableBulkActions",
        "Reset table",
    ]
    missing = [item for item in required_old if item not in old_region]
    if missing:
        raise ValueError(
            "原手工表格结构不完整，拒绝替换：" + ", ".join(missing)
        )

    replacement = textwrap.dedent("""\
        <DataTable
          table={table}
          renderToolbar={() => (
            <>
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
            </>
          )}
          renderPagination={() => (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm text-muted-foreground">
                {table.getFilteredSelectedRowModel().rows.length} of{' '}
                {table.getFilteredRowModel().rows.length} row(s) selected.
              </p>
              <DataTablePagination table={table} />
            </div>
          )}
          renderBulkActions={() => (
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
          )}
        />""")

    replacement = textwrap.indent(replacement, indent)
    return source[:start] + replacement + source[end:]


def verify(source):
    import_match = re.search(
        r"import\s*\{(?P<names>[^}]+)\}\s*"
        r"from\s*(['\"])@kumo-group/ui/components/data-table\2",
        source,
        re.S,
    )
    if not import_match:
        raise ValueError("找不到 DataTable 导入")

    names = import_match.group("names")
    if not re.search(r"(?<![\w$])DataTable(?![\w$])", names):
        raise ValueError("DataTable 未加入 named import")

    if not re.search(r"<DataTable\b", source):
        raise ValueError("没有使用 DataTable JSX")

    for prop in (
        "renderToolbar={() =>",
        "renderPagination={() =>",
        "renderBulkActions={() =>",
    ):
        if prop not in source:
            raise ValueError(f"缺少 DataTable 插槽：{prop}")

    if "flexRender(" in source:
        raise ValueError("仍然存在手工 flexRender")

    if re.search(r"<table\b", source):
        raise ValueError("仍然存在手工 table")

    for name in (
        "DataTableToolbar",
        "DataTableBulkActions",
        "DataTablePagination",
        "DataTableFacetedFilter",
        "DataTableViewOptions",
    ):
        if name not in source:
            raise ValueError(f"缺少原有辅助组件：{name}")


def main():
    logs = []

    if not APP.is_file() or not APP_PACKAGE.is_file():
        finish(["FAIL: registry-test 文件不存在"], 1)

    original = APP.read_text(encoding="utf-8")
    source = original

    try:
        source = add_datatable_import(source)
        source = remove_flex_render_import(source)
        source = replace_manual_table(source)
        verify(source)
    except ValueError as exc:
        finish(["FAIL: DataTable 自动接入失败", str(exc)], 1)

    if source != original:
        APP.write_text(source, encoding="utf-8")
        logs.append("PASS: registry-test 已接入通用 DataTable")
    else:
        logs.append("PASS: registry-test 已经接入，无需重复修改")

    package = json.loads(APP_PACKAGE.read_text(encoding="utf-8"))
    dependency = package.get("dependencies", {}).get("@kumo-group/ui")
    logs.append(f"INFO: @kumo-group/ui dependency = {dependency}")

    if not isinstance(dependency, str) or not dependency.startswith("file:"):
        finish(
            logs + ["FAIL: UI 包不是本地 tarball 消费方式，需核对依赖配置"],
            1,
        )

    print("RUN: pnpm --filter registry-test build")
    result = subprocess.run(
        ["pnpm", "--filter", "registry-test", "build"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.returncode != 0:
        logs.append(
            f"FAIL: registry-test build (exit={result.returncode})"
        )
        logs.extend(result.stdout.splitlines()[-25:])
        finish(logs, result.returncode)

    logs.append("PASS: registry-test build")
    logs.append("PASS: DataTable consumer integration")
    finish(logs)


if __name__ == "__main__":
    main()
