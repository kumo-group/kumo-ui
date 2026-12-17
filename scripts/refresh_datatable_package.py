
#!/usr/bin/env python3
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
PACKAGE = Path("/tmp/kumo-group-ui-0.1.1.tgz")


def fail(message, details=None):
    lines = ["FAIL: " + message]
    if details:
        lines.extend(details)
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    sys.exit(1)


def run(command, label):
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode:
        fail(label, result.stdout.splitlines()[-35:])
    return result.stdout


def main():
    logs = []

    # 1. 构建 UI 包
    run(
        ["pnpm", "--filter", "@kumo-group/ui", "build"],
        "UI package build",
    )
    logs.append("PASS: @kumo-group/ui build")

    # 2. 重新打包
    run(
        [
            "pnpm", "--filter", "@kumo-group/ui",
            "pack", "--pack-destination", "/tmp",
        ],
        "UI package pack",
    )
    if not PACKAGE.is_file():
        fail(f"找不到打包文件: {PACKAGE}")
    logs.append("PASS: package packed")

    # 3. 刷新 registry-test 的 file: 依赖
    run(
        [
            "pnpm", "install",
            "--filter", "registry-test",
            "--no-frozen-lockfile",
        ],
        "registry-test dependency install",
    )
    logs.append("PASS: registry-test dependencies refreshed")

    # 4. 检查消费者实际解析到的声明文件
    check = r"""
const fs = require('fs');
const path = require('path');

const app = path.resolve('apps/registry-test');
const pkg = path.join(
  app, 'node_modules/@kumo-group/ui/package.json'
);

if (!fs.existsSync(pkg)) {
  console.error('FAIL: installed package.json not found:', pkg);
  process.exit(1);
}

const meta = JSON.parse(fs.readFileSync(pkg, 'utf8'));
const exp = meta.exports?.['./components/data-table'];
const types = typeof exp === 'string'
  ? exp
  : exp?.types;

if (!types) {
  console.error('FAIL: data-table types export missing');
  console.error(JSON.stringify(exp, null, 2));
  process.exit(1);
}

const declaration = path.resolve(path.dirname(pkg), types);
console.log('PACKAGE:', fs.realpathSync(pkg));
console.log('DECLARATION:', declaration);

if (!fs.existsSync(declaration)) {
  console.error('FAIL: declaration file not found');
  process.exit(1);
}

const content = fs.readFileSync(declaration, 'utf8');
console.log('HAS_DATATABLE_EXPORT:',
  /export\s*\{[^}]*\bDataTable\b[^}]*\}/s.test(content)
  || /export\s*\{\s*DataTable\s*\}/.test(content)
);

if (!/export\s*\{[^}]*\bDataTable\b[^}]*\}/s.test(content)
    && !/export\s*\{\s*DataTable\s*\}/.test(content)) {
  console.error('DECLARATION CONTENT:');
  console.error(content);
  process.exit(1);
}
"""
    output = run(
        ["node", "-e", check],
        "installed DataTable declaration verification",
    )
    logs.extend(
        line for line in output.splitlines()
        if line.startswith(("PACKAGE:", "DECLARATION:", "HAS_DATATABLE"))
    )
    logs.append("PASS: installed declaration exports DataTable")

    # 5. 构建消费者
    run(
        ["pnpm", "--filter", "registry-test", "build"],
        "registry-test build",
    )
    logs.append("PASS: registry-test build")
    logs.append("PASS: DataTable package refresh complete")

    LOG.write_text("\n".join(logs) + "\n", encoding="utf-8")
    print("\n".join(logs))


if __name__ == "__main__":
    main()
