
#!/usr/bin/env python3
from pathlib import Path
import subprocess
import re

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

SKIP = {
    ".git", "node_modules", "dist", "build", ".next",
    ".turbo", "coverage", ".pnpm",
}

PATTERNS = [
    r"CommandMenu",
    r"SearchProvider",
    r"CommandDialog",
    r"CommandInput",
    r"cmdk",
    r"metaKey",
    r"ctrlKey",
    r"keydown",
    r"onClick",
]

def git_info():
    result = subprocess.run(
        ["git", "status", "--short", "--branch"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    return result.stdout.strip() or "(empty)"

def find_reference():
    candidates = [
        ROOT.parent / "shadcn-admin-main",
        ROOT.parent.parent / "shadcn-admin-main",
        Path.home() / "github" / "shadcn-admin-main",
    ]
    for path in candidates:
        if path.is_dir():
            return path
    return None

def scan(root, label):
    lines = [f"===== {label}: {root} ====="]
    if not root or not root.is_dir():
        lines.append("NOT FOUND")
        return lines

    matches = []
    for path in root.rglob("*"):
        if not path.is_file() or any(p in SKIP for p in path.parts):
            continue
        if path.suffix not in {".ts", ".tsx", ".js", ".jsx", ".json"}:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        found = [
            i for i, line in enumerate(content.splitlines())
            if any(re.search(pattern, line, re.I) for pattern in PATTERNS)
        ]
        if found:
            matches.append((path, content.splitlines(), found))

    for path, content, found in matches:
        lines.append(f"\n--- {path.relative_to(root)} ---")
        selected = set()
        for index in found:
            selected.update(range(max(0, index - 5), min(len(content), index + 7)))
        previous = -2
        for index in sorted(selected):
            if index > previous + 1:
                lines.append("...")
            lines.append(f"{index + 1}: {content[index]}")
            previous = index

    lines.append(f"\nMATCHED FILES: {len(matches)}")
    return lines

def main():
    output = [
        "COMMAND MENU SOURCE INSPECTION",
        f"REPOSITORY: {ROOT}",
        "",
        "===== GIT STATUS =====",
        git_info(),
    ]

    reference = find_reference()
    output.extend([
        "",
        "===== REFERENCE LOCATION =====",
        str(reference) if reference else "shadcn-admin-main NOT FOUND",
    ])

    output.extend(scan(ROOT, "KUMO UI"))
    if reference:
        output.extend(scan(reference, "UPSTREAM REFERENCE"))

    LOG.write_text("\n".join(output) + "\n", encoding="utf-8")
    print(f"Inspection complete: {LOG}")
    print(f"Reference: {reference or 'NOT FOUND'}")
    print(f"Log lines: {len(output)}")

if __name__ == "__main__":
    main()
