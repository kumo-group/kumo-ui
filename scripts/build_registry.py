
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_FILE = ROOT / "registry" / "registry.json"
UI_PACKAGE = ROOT / "packages" / "ui"
IMPORT_RE = re.compile(
    r"""(?:from\s*|import\s*)["'](@kumo-group/ui/[^"']+)["']"""
)


class RegistryError(Exception):
    pass


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RegistryError(f"文件不存在: {path.relative_to(ROOT)}")
    except json.JSONDecodeError as exc:
        raise RegistryError(f"JSON 格式错误: {path}: {exc}")


def resolve_ui_import(module: str) -> bool:
    """Resolve @kumo-group/ui subpath against packages/ui/src."""
    subpath = module.removeprefix("@kumo-group/ui/")
    source = UI_PACKAGE / "src" / subpath

    candidates = [
        source,
        source.with_suffix(".ts"),
        source.with_suffix(".tsx"),
        source.with_suffix(".js"),
        source.with_suffix(".jsx"),
        source / "index.ts",
        source / "index.tsx",
    ]

    return any(path.is_file() for path in candidates)


def validate() -> None:
    if not REGISTRY_FILE.is_file():
        raise RegistryError("找不到 registry/registry.json")

    registry = read_json(REGISTRY_FILE)
    items = registry.get("items")

    if not isinstance(items, list):
        raise RegistryError("registry.json 的 items 必须是数组")

    errors: list[str] = []
    names: set[str] = set()
    targets: set[str] = set()

    for item in items:
        name = item.get("name")
        if not name:
            errors.append("发现没有 name 的条目")
            continue

        if name in names:
            errors.append(f"条目名称重复: {name}")
        names.add(name)

        files = item.get("files", [])
        if not files:
            errors.append(f"{name}: 没有配置 files")
            continue

        for file in files:
            source = REGISTRY_FILE.parent / file.get("path", "")
            target = file.get("target")

            if not file.get("path"):
                errors.append(f"{name}: 文件没有配置 path")
                continue

            if not source.is_file():
                errors.append(
                    f"{name}: 源文件不存在: {file['path']}"
                )
                continue

            if not target:
                errors.append(f"{name}: 文件没有配置 target")
            elif target in targets:
                errors.append(f"安装目标重复: {target}")
            else:
                targets.add(target)

            content = source.read_text(encoding="utf-8")

            for module in IMPORT_RE.findall(content):
                if not resolve_ui_import(module):
                    errors.append(
                        f"{name}: 无法解析 npm 包源码导入 "
                        f"{module} ({file['path']})"
                    )

    # 检查 Registry 内部依赖。
    for item in items:
        for dependency in item.get("registryDependencies", []):
            if dependency.startswith(("http://", "https://", "@")):
                continue
            if dependency not in names:
                errors.append(
                    f"{item.get('name')}: "
                    f"registryDependencies 引用了不存在的条目 "
                    f"{dependency}"
                )

    if errors:
        raise RegistryError(
            "Registry 校验失败：\n  - " + "\n  - ".join(errors)
        )

    print(f"[OK] Registry 条目: {len(items)}")
    print(f"[OK] 源文件: {sum(len(i.get('files', [])) for i in items)}")
    print(f"[OK] 安装目标: {len(targets)}")
    print("[OK] npm 包源码导入检查通过")


def find_shadcn() -> Path:
    candidates = [
        UI_PACKAGE / "node_modules" / ".bin" / "shadcn",
        UI_PACKAGE / "node_modules" / ".bin" / "shadcn.cmd",
        ROOT / "node_modules" / ".bin" / "shadcn",
        ROOT / "node_modules" / ".bin" / "shadcn.cmd",
    ]

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    executable = shutil.which("shadcn")
    if executable:
        return Path(executable)

    raise RegistryError(
        "找不到 shadcn CLI。请确认 packages/ui 的依赖已安装。"
    )


def build() -> None:
    cli = find_shadcn()

    print(f"[BUILD] {cli}")
    result = subprocess.run(
        [str(cli), "build"],
        cwd=ROOT,
        check=False,
    )

    if result.returncode != 0:
        raise RegistryError(
            f"shadcn Registry 构建失败，退出码: {result.returncode}"
        )

    output = ROOT / "public" / "r"
    if not output.is_dir():
        raise RegistryError(
            "构建命令执行成功，但没有找到 public/r 输出目录"
        )

    generated = sorted(output.glob("*.json"))
    print(f"[OK] Registry 构建完成: {output.relative_to(ROOT)}")
    print(f"[OK] 生成 JSON 文件: {len(generated)}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate and build Kumo UI Registry"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查，不执行构建",
    )
    args = parser.parse_args()

    try:
        validate()
        if not args.check:
            build()
        return 0
    except RegistryError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
