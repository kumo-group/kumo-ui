
#!/usr/bin/env python3

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_ITEM = Path("/tmp/kumo-ui-registry-build/command-menu.json")
WORKDIR = Path("/tmp/kumo-command-menu-test")


def run(command):
    print(f"\n$ {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=WORKDIR, check=True)


def main():
    if not REGISTRY_ITEM.is_file():
        sys.exit(f"Missing registry build: {REGISTRY_ITEM}")

    item = json.loads(REGISTRY_ITEM.read_text())

    if item.get("name") != "command-menu":
        sys.exit("Unexpected registry item")

    files = item.get("files", [])
    component = next(
        (f for f in files if f.get("type") == "registry:ui"),
        None,
    )
    if not component or not component.get("content"):
        sys.exit("CommandMenu source content missing")

    WORKDIR.mkdir(parents=True, exist_ok=True)
    (WORKDIR / "components").mkdir(exist_ok=True)
    (WORKDIR / "src").mkdir(exist_ok=True)

    (WORKDIR / "components/command-menu.tsx").write_text(
        component["content"]
    )

    package = {
        "name": "kumo-command-menu-consumer",
        "private": True,
        "version": "1.0.0",
        "type": "module",
        "dependencies": {
            "@kumo-group/ui": "^0.1.1",
            "react": "^19.3.1",
            "react-dom": "^19.3.1",
        },
        "devDependencies": {
            "@types/react": "^19.0.0",
            "@types/react-dom": "^19.0.0",
            "typescript": "^5.8.0",
        },
    }

    (WORKDIR / "package.json").write_text(
        json.dumps(package, indent=2) + "\n"
    )

    tsconfig = {
        "compilerOptions": {
            "target": "ES2022",
            "module": "ESNext",
            "moduleResolution": "Bundler",
            "jsx": "react-jsx",
            "strict": True,
            "skipLibCheck": True,
            "noEmit": True,
        },
        "include": ["src", "components"],
    }

    (WORKDIR / "tsconfig.json").write_text(
        json.dumps(tsconfig, indent=2) + "\n"
    )

    test_source = '''\
import { CommandMenu } from "../components/command-menu"

export function Test() {
  return (
    <CommandMenu
      open
      onOpenChange={() => {}}
      groups={[
        {
          id: "general",
          heading: "General",
          items: [
            {
              id: "dashboard",
              label: "Dashboard",
              keywords: ["home"],
              shortcut: "⌘D",
              onSelect: () => {},
            },
          ],
        },
      ]}
    />
  )
}
'''

    (WORKDIR / "src/test.tsx").write_text(test_source)

    print(f"Consumer project: {WORKDIR}")
    print("Registry source copied successfully.")

    run(["pnpm", "install"])
    run(["pnpm", "exec", "tsc"])

    print("\nCommandMenu consumer TypeScript validation passed.")


if __name__ == "__main__":
    main()
