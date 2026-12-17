
#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "feat/sidebar-primitives"
HOOK = ROOT / "packages/ui/src/hooks/use-table-url-state.ts"
LOG = ROOT / "1.txt"


class StepError(RuntimeError):
    pass


def main() -> int:
    output: list[str] = []

    def log(message: str = "") -> None:
        output.append(message)
        print(message)

    def run(*args: str, check: bool = True) -> int:
        log(f"\n$ {' '.join(args)}")
        result = subprocess.run(
            args,
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if result.stdout:
            log(result.stdout.rstrip())
        log(f"[exit code: {result.returncode}]")
        if check and result.returncode:
            raise StepError(f"命令执行失败: {' '.join(args)}")
        return result.returncode

    try:
        log("Kumo UI - Step 3: DataTable")
        log(f"开始时间: {datetime.now().isoformat(timespec='seconds')}")
        log(f"仓库: {ROOT}")

        if not (ROOT / ".git").exists():
            raise StepError("当前目录不是 Git 仓库")

        branch = subprocess.check_output(
            ["git", "branch", "--show-current"],
            cwd=ROOT,
            text=True,
        ).strip()

        log(f"当前分支: {branch}")
        if branch != BRANCH:
            raise StepError(
                f"分支不正确，要求 {BRANCH}，当前为 {branch}"
            )

        if not HOOK.is_file():
            raise StepError(f"Hook 文件不存在: {HOOK}")

        source = HOOK.read_text(encoding="utf-8")
        original = source

        # 确保 ensurePageInRange 的引用稳定。
        if "const ensurePageInRange = useCallback(" in source:
            log("ensurePageInRange 已使用 useCallback，无需修改")
        else:
            if not re.search(
                r"import\s*\{[^}]*\buseMemo\b[^}]*\}\s*from\s*'react'",
                source,
            ):
                raise StepError(
                    "无法确认 React Hook import 格式，拒绝自动修改"
                )

            source = re.sub(
                r"import\s*\{([^}]*)\}\s*from\s*'react'",
                lambda m: (
                    "import {"
                    + (
                        " useCallback,"
                        if "useCallback" not in m.group(1)
                        else ""
                    )
                    + m.group(1)
                    + "} from 'react'"
                ),
                source,
                count=1,
            )

            pattern = re.compile(
                r"  const ensurePageInRange = \(\s*"
                r"pageCount: number,\s*"
                r"opts: \{ resetTo\?: 'first' \| 'last' \} = "
                r"\{ resetTo: 'first' \}\s*"
                r"\) => \{(?P<body>.*?)\n  \}\n\n  return \{",
                re.S,
            )

            match = pattern.search(source)
            if not match:
                raise StepError(
                    "未找到预期的 ensurePageInRange 实现。"
                    "文件结构可能已变化，拒绝猜测修改。"
                )

            body = match.group("body")
            replacement = (
                "  const ensurePageInRange = useCallback((\n"
                "    pageCount: number,\n"
                "    opts: { resetTo?: 'first' | 'last' } = "
                "{ resetTo: 'first' }\n"
                "  ) => {"
                + body
                + "\n  }, [search, navigate, pageKey, defaultPage])\n\n"
                "  return {"
            )

            source = source[:match.start()] + replacement + source[match.end():]

            if source == original:
                raise StepError("Hook 修改未产生任何变化")

            HOOK.write_text(source, encoding="utf-8")
            log("已稳定 ensurePageInRange 回调引用")

        # 检查 DataTable 现有公共导出，不重建已有组件。
        index_file = ROOT / "packages/ui/src/components/data-table/index.ts"
        if not index_file.is_file():
            raise StepError("DataTable index.ts 不存在")

        index_source = index_file.read_text(encoding="utf-8")
        expected_exports = [
            "DataTablePagination",
            "DataTableColumnHeader",
            "DataTableToolbar",
            "DataTableBulkActions",
            "DataTableFacetedFilter",
            "DataTableViewOptions",
        ]

        log("\nDataTable 公共导出检查:")
        for name in expected_exports:
            found = name in index_source
            log(f"  {'OK' if found else 'MISSING'} {name}")

        missing = [
            name for name in expected_exports
            if name not in index_source
        ]
        if missing:
            raise StepError(
                "DataTable 公共导出缺失: " + ", ".join(missing)
            )

        # 检查 URL Hook 的关键行为代码。
        hook_checks = {
            "分页状态": "onPaginationChange",
            "全局搜索": "onGlobalFilterChange",
            "列筛选": "onColumnFiltersChange",
            "越界页处理": "ensurePageInRange",
            "URL 替换导航": "replace: true",
        }

        log("\nURL Hook 行为检查:")
        for label, token in hook_checks.items():
            found = token in source
            log(f"  {'OK' if found else 'MISSING'} {label}")

        if not all(token in source for token in hook_checks.values()):
            raise StepError("URL Hook 缺少必要行为")

        # 类型检查和正式构建。
        run("pnpm", "--filter", "@kumo-group/ui", "typecheck")
        run("pnpm", "--filter", "@kumo-group/ui", "build")

        log("\nGit 状态:")
        run("git", "status", "--short", check=False)

        log("\n变更摘要:")
        run(
            "git", "diff", "--",
            "packages/ui/src/hooks/use-table-url-state.ts",
            check=False,
        )

        log("\nStep 3 Hook 检查及构建通过。")
        return 0

    except Exception as exc:
        log(f"\nERROR: {exc}")
        return 1

    finally:
        LOG.write_text("\n".join(output) + "\n", encoding="utf-8")
        print(f"\n执行日志已写入: {LOG}")


if __name__ == "__main__":
    sys.exit(main())
