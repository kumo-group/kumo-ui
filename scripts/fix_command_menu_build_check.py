
#!/usr/bin/env python3
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "packages/ui/scripts/finish-build.mjs"
LOG = ROOT / "1.txt"

def fail(message):
    LOG.write_text("FAIL: " + message + "\n", encoding="utf-8")
    print("FAIL:", message)
    sys.exit(1)

source = CHECK.read_text(encoding="utf-8")

# CommandMenu 不能放在 DataTable 的 exports 校验数组中。
source = source.replace('  "CommandMenu",\n', '')

if 'dist/components/command-menu.js' not in source:
    marker = '  "dist/components/sonner.d.ts",'
    if source.count(marker) != 1:
        fail("无法定位 requiredFiles")
    source = source.replace(
        marker,
        marker + '''
  "dist/components/command-menu.js",
  "dist/components/command-menu.d.ts",''',
        1,
    )

validation = '''
for (const file of [
  "dist/components/command-menu.d.ts",
  "dist/components/command-menu.js",
]) {
  const content = await readFile(file, "utf8");
  if (!content.includes("CommandMenu")) {
    throw new Error(`CommandMenu export missing in ${file}`);
  }
}
'''

if "CommandMenu export missing in" not in source:
    marker = 'console.log("@kumo-group/ui: build output validated");'
    if source.count(marker) != 1:
        fail("无法定位构建验证结束位置")
    source = source.replace(marker, validation + "\n" + marker, 1)

source = source.replace(
    "DataTable exports validated (7); CommandMenu output validated",
    "DataTable exports validated (6); CommandMenu export validated",
)

CHECK.write_text(source, encoding="utf-8")

commands = [
    ["pnpm", "--filter", "@kumo-group/ui", "build"],
    ["pnpm", "--filter", "@kumo-group/demo", "build"],
]

results = []
for command in commands:
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode:
        results.append("FAIL: " + " ".join(command))
        results.extend(result.stdout.splitlines()[-35:])
        LOG.write_text("\n".join(results) + "\n", encoding="utf-8")
        print("\n".join(results))
        sys.exit(result.returncode)
    results.append("PASS: " + " ".join(command))

results.append("PASS: CommandMenu migration build validation")
LOG.write_text("\n".join(results) + "\n", encoding="utf-8")
print("\n".join(results))
