
#!/usr/bin/env python3

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "packages/ui"

command = [
    "pnpm", "exec", "tsc",
    "-p", "tsconfig.build.json",
    "--listEmittedFiles",
    "--pretty", "false",
]

print("Working directory:", PACKAGE)
print("Command:", " ".join(command))
print("=" * 80)

result = subprocess.run(
    command,
    cwd=PACKAGE,
    text=True,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)

print(result.stdout)
print("=" * 80)
print("Exit code:", result.returncode)

dist = PACKAGE / "dist"
declarations = sorted(dist.rglob("*.d.ts")) if dist.exists() else []

print("\nGenerated declaration files:", len(declarations))
for path in declarations:
    print(path.relative_to(ROOT))

data_table = dist / "components/data-table/index.d.ts"
print("\nDataTable declaration exists:", data_table.is_file())

if result.returncode != 0:
    sys.exit(result.returncode)

if not data_table.is_file():
    print("\nERROR: TypeScript did not produce the required DataTable declaration.")
    sys.exit(2)
