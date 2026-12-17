#!/usr/bin/env python3
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "packages/theme/src/theme.css"
content = path.read_text(encoding="utf-8")

dark_start = content.find(".dark {")
if dark_start < 0:
    raise SystemExit("Dark theme block not found")

dark_end = content.find("\n}", dark_start)
if dark_end < 0:
    raise SystemExit("Dark theme block end not found")

dark_block = content[dark_start:dark_end]

variables = [
    "--sidebar:",
    "--sidebar-foreground:",
    "--sidebar-primary:",
    "--sidebar-primary-foreground:",
    "--sidebar-accent:",
    "--sidebar-accent-foreground:",
    "--sidebar-border:",
    "--sidebar-ring:",
]

missing = [
    variable
    for variable in variables
    if variable not in dark_block
]

if not missing:
    print("Dark sidebar variables already exist; no changes made.")
    raise SystemExit(0)

if len(missing) != len(variables):
    raise SystemExit(
        f"Partial sidebar theme found: {missing}. "
        "Inspect manually; no changes made."
    )

addition = """
  --sidebar: var(--background);
  --sidebar-foreground: var(--foreground);
  --sidebar-primary: var(--primary);
  --sidebar-primary-foreground: var(--primary-foreground);
  --sidebar-accent: var(--accent);
  --sidebar-accent-foreground: var(--accent-foreground);
  --sidebar-border: var(--border);
  --sidebar-ring: var(--ring);"""

updated = content[:dark_end] + addition + content[dark_end:]
path.write_text(updated, encoding="utf-8")

print("Added dark sidebar theme variables.")