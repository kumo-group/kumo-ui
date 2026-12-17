
#!/usr/bin/env python3
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "packages/ui/src/components/data-table/data-table.tsx"
LOG = ROOT / "1.txt"
PACKAGE = ROOT / "packages/ui/package.json"

def write_log(lines):
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")

def fail(message, logs):
    logs.append(f"FAIL: {message}")
    write_log(logs)
    print(f"FAIL: {message}")
    print(f"日志：{LOG}")
    sys.exit(1)

def run_check(name, command, logs):
    print(f"RUN: {name}")
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode == 0:
        logs.append(f"PASS: {name}")
        print(f"PASS: {name}")
        return

    # 日志只保留失败摘要，避免写入大量构建输出。
    output = result.stdout.splitlines()
    logs.append(f"FAIL: {name} (exit={result.returncode})")
    for line in output[-25:]:
        logs.append(line[:500])
    write_log(logs)
    print(f"FAIL: {name} (exit={result.returncode})")
    print(f"详细摘要见：{LOG}")
    sys.exit(result.returncode)

def main():
    logs = []

    if not TARGET.is_file():
        fail(f"目标文件不存在：{TARGET}", logs)

    source = TARGET.read_text(encoding="utf-8")

    old = """      {renderToolbar?.(table)}

      {renderBulkActions?.(table)}

      <Table className={tableClassName}>"""

    new = """      {renderToolbar?.(table)}

      <Table className={tableClassName}>"""

    pagination = """      {renderPagination?.(table)}
    </div>"""

    replacement = """      {renderPagination?.(table)}

      {renderBulkActions?.(table)}
    </div>"""

    if old in source and pagination in source:
        source = source.replace(old, new, 1)
        source = source.replace(pagination, replacement, 1)
        TARGET.write_text(source, encoding="utf-8")
        logs.append("PASS: DataTable 渲染顺序已调整")
        print("PASS: 已调整 DataTable 渲染顺序")
    else:
        # 允许重复执行，但不允许文件结构与预期不符。
        expected = [
            "{renderToolbar?.(table)}",
            "<Table className={tableClassName}>",
            "{renderPagination?.(table)}",
            "{renderBulkActions?.(table)}",
        ]
        positions = [source.find(item) for item in expected]
        if any(pos < 0 for pos in positions) or positions != sorted(positions):
            fail("源码结构与预期不符，未自动修改", logs)
        logs.append("PASS: DataTable 渲染顺序已经正确")
        print("PASS: 渲染顺序已经正确")

    # 再次检查实际源码顺序。
    source = TARGET.read_text(encoding="utf-8")
    markers = [
        "{renderToolbar?.(table)}",
        "<Table className={tableClassName}>",
        "{renderPagination?.(table)}",
        "{renderBulkActions?.(table)}",
    ]
    positions = [source.find(item) for item in markers]
    if any(pos < 0 for pos in positions) or positions != sorted(positions):
        fail("渲染顺序检查失败", logs)

    logs.append("PASS: 渲染顺序检查")

    if not PACKAGE.is_file():
        fail("packages/ui/package.json 不存在", logs)

    package = json.loads(PACKAGE.read_text(encoding="utf-8"))
    scripts = package.get("scripts", {})

    for script_name in ("typecheck", "build"):
        if script_name not in scripts:
            logs.append(f"SKIP: package script 不存在：{script_name}")
            print(f"SKIP: 未定义 {script_name} script")
            continue

        run_check(
            f"@kumo-group/ui {script_name}",
            ["pnpm", "--filter", "@kumo-group/ui", script_name],
            logs,
        )

    logs.append("PASS: DataTable 修复脚本执行完成")
    write_log(logs)
    print("PASS: Step 3 DataTable 修复检查完成")
    print(f"日志：{LOG}")

if __name__ == "__main__":
    main()
