
#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "feat/sidebar-primitives"

PACKAGE_FILE = ROOT / "packages/ui/package.json"
COMPONENT_FILE = ROOT / "packages/ui/src/components/sonner.tsx"
BUILD_CHECK_FILE = ROOT / "packages/ui/scripts/finish-build.mjs"
REGISTRY_FILE = ROOT / "registry/components/ui-primitives/ui-primitives.ts"


def run(*args: str) -> str:
    result = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(args)}\n{result.stderr}"
        )
    return result.stdout.strip()


def replace_once(content: str, old: str, new: str, filename: Path) -> str:
    count = content.count(old)
    if count == 1:
        return content.replace(old, new)
    if count == 0 and new in content:
        return content
    raise RuntimeError(
        f"Cannot safely patch {filename.relative_to(ROOT)}: "
        f"expected one insertion point, found {count}"
    )


def main() -> None:
    if not (ROOT / ".git").exists():
        raise RuntimeError("Not a Git repository.")

    branch = run("git", "branch", "--show-current")
    if branch != BRANCH:
        raise RuntimeError(
            f"Wrong branch: {branch!r}. "
            f"Switch to {BRANCH!r} before running this script."
        )

    for path in (
        PACKAGE_FILE,
        BUILD_CHECK_FILE,
        REGISTRY_FILE,
    ):
        if not path.is_file():
            raise RuntimeError(f"Required file not found: {path}")

    # 1. Add Sonner as a runtime dependency.
    package = json.loads(PACKAGE_FILE.read_text(encoding="utf-8"))
    dependencies = package.setdefault("dependencies", {})
    dependencies.setdefault("sonner", "^2.0.7")
    PACKAGE_FILE.write_text(
        json.dumps(package, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 2. Add an application-independent Toaster component.
    component = """'use client'

import * as React from 'react'
import { Toaster as Sonner, type ToasterProps } from 'sonner'

function Toaster({
  theme = 'system',
  className,
  style,
  ...props
}: ToasterProps) {
  return (
    <Sonner
      theme={theme}
      className={className}
      style={{
        '--normal-bg': 'var(--popover)',
        '--normal-text': 'var(--popover-foreground)',
        '--normal-border': 'var(--border)',
        ...style,
      } as React.CSSProperties}
      {...props}
    />
  )
}

export { Toaster }
"""

    if COMPONENT_FILE.exists():
        existing = COMPONENT_FILE.read_text(encoding="utf-8")
        if existing != component:
            raise RuntimeError(
                f"{COMPONENT_FILE.relative_to(ROOT)} already exists "
                "with different content; refusing to overwrite."
            )
    else:
        COMPONENT_FILE.write_text(component, encoding="utf-8")

    # 3. Include Sonner in the package build-output validation.
    build_check = BUILD_CHECK_FILE.read_text(encoding="utf-8")
    build_check = replace_once(
        build_check,
        '  "dist/components/sidebar.d.ts",\n',
        '  "dist/components/sidebar.d.ts",\n'
        '  "dist/components/sonner.js",\n'
        '  "dist/components/sonner.d.ts",\n',
        BUILD_CHECK_FILE,
    )
    BUILD_CHECK_FILE.write_text(build_check, encoding="utf-8")

    # 4. Expose Toaster through the existing UI primitives registry item.
    registry = REGISTRY_FILE.read_text(encoding="utf-8")
    registry = replace_once(
        registry,
        "export {\n  Switch,\n} from \"@kumo-group/ui/components/switch\"\n",
        "export {\n  Switch,\n} from \"@kumo-group/ui/components/switch\"\n\n"
        "export {\n  Toaster,\n} from \"@kumo-group/ui/components/sonner\"\n",
        REGISTRY_FILE,
    )
    REGISTRY_FILE.write_text(registry, encoding="utf-8")

    print("Step 2 changes applied:")
    print(f"  - {COMPONENT_FILE.relative_to(ROOT)}")
    print(f"  - {PACKAGE_FILE.relative_to(ROOT)}")
    print(f"  - {BUILD_CHECK_FILE.relative_to(ROOT)}")
    print(f"  - {REGISTRY_FILE.relative_to(ROOT)}")

    # 5. Refresh lockfile and build the UI package.
    print("\nUpdating pnpm lockfile...")
    run("pnpm", "install", "--lockfile-only")

    print("\nBuilding @kumo-group/ui...")
    run("pnpm", "--filter", "@kumo-group/ui", "build")

    print("\nStep 2 Sonner integration build passed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
