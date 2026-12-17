
from pathlib import Path
import re

root = Path(__file__).resolve().parent.parent

# 1. Replace fs.globSync with a Node-version-independent directory walker.
vite = root / "packages/ui/vite.config.ts"
source = vite.read_text()

source = source.replace(
    'import { globSync } from "node:fs";',
    'import { readdirSync } from "node:fs";',
)

source = source.replace(
    '''const entries = Object.fromEntries(
  globSync("**/*.{ts,tsx}", { cwd: root })
    .filter((file) => !file.endsWith(".d.ts"))
    .map((file) => [
      file.replace(/\\.(tsx?|jsx?)$/, ""),
      resolve(root, file),
    ]),
);''',
    '''function collectEntries(dir: string, prefix = ""): Record<string, string> {
  const entries: Record<string, string> = {};

  for (const item of readdirSync(dir, { withFileTypes: true })) {
    const relative = prefix ? `${prefix}/${item.name}` : item.name;
    const absolute = resolve(dir, item.name);

    if (item.isDirectory()) {
      Object.assign(entries, collectEntries(absolute, relative));
      continue;
    }

    if (!/\\.tsx?$/.test(item.name) || item.name.endsWith(".d.ts")) {
      continue;
    }

    if (relative === "styles/build.ts") {
      continue;
    }

    entries[relative.replace(/\\.tsx?$/, "")] = absolute;
  }

  return entries;
}

const entries = collectEntries(root);''',
)

vite.write_text(source.rstrip() + "\n")
print("updated: packages/ui/vite.config.ts")

# 2. Fix the JSONC path-removal expression.
script = root / "scripts/configure-build.py"
source = script.read_text()

source = re.sub(
    r'content = re\.sub\(\s*r.*?'
    r'"\s*,\s*'
    r'"",\s*'
    r'content,\s*'
    r'\)',
    '''content = re.sub(
            r'(?m)^[ \\\\t]*"@kumo/ui/\\\\*"[ \\\\t]*:[ \\\\t]*\\\\[[^\\\\n]*\\\\],[ \\\\t]*\\\\n',
            "",
            content,
        )''',
    source,
    count=1,
    flags=re.DOTALL,
)

script.write_text(source)
print("updated: scripts/configure-build.py")
