
#!/usr/bin/env python3

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "packages/ui"
CSS = UI / "src/styles/globals.css"

EXTENSIONS = {".ts", ".tsx", ".js", ".jsx"}

def source_files():
    return sorted(
        p for p in (UI / "src").rglob("*")
        if p.is_file()
        and p.suffix in EXTENSIONS
        and "node_modules" not in p.parts
    )

def extract_expression(text, start):
    """Extract balanced JSX expression beginning at {."""
    depth = 0
    quote = None
    escaped = False

    for i in range(start, len(text)):
        c = text[i]

        if quote:
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == quote:
                quote = None
            continue

        if c in ("'", '"', "`"):
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]

    return text[start + 1:]

def inspect_expression(expr):
    findings = []

    # Template literals containing runtime interpolation.
    for match in re.finditer(r"`([^`]*\$\{[^`]*\}[^`]*)`", expr):
        findings.append(("TEMPLATE_INTERPOLATION", match.group(0)))

    # String concatenation.
    if re.search(r"""['"][^'"]*['"]\s*\+|\+\s*['"][^'"]*['"]""", expr):
        findings.append(("STRING_CONCATENATION", expr.strip()[:180]))

    # Common utility prefix interpolation.
    if re.search(
        r"""(?:bg|text|border|ring|p|px|py|m|mx|my|w|h|gap)-\$\{""",
        expr
    ):
        findings.append(("DYNAMIC_UTILITY_NAME", expr.strip()[:180]))

    return findings

def main():
    files = source_files()

    print("=== Tailwind Dynamic Class Audit ===")
    print(f"Source files: {len(files)}")

    total = 0

    for path in files:
        content = path.read_text(errors="replace")

        # Inspect JSX className expressions.
        for match in re.finditer(r"\b(?:className|class)\s*=\s*\{", content):
            expr = extract_expression(content, match.end() - 1)
            findings = inspect_expression(expr)

            if findings:
                line = content.count("\n", 0, match.start()) + 1
                for kind, value in findings:
                    total += 1
                    print(
                        f"{path.relative_to(ROOT)}:{line}: "
                        f"[{kind}] {value}"
                    )

        # Inspect template literals passed to common class helpers.
        for match in re.finditer(
            r"\b(?:cn|clsx|classnames|cva|tv)\s*\(",
            content
        ):
            start = match.end()
            line = content.count("\n", 0, match.start()) + 1
            window = content[start:start + 1200]

            findings = inspect_expression(window)
            for kind, value in findings:
                total += 1
                print(
                    f"{path.relative_to(ROOT)}:{line}: "
                    f"[HELPER_{kind}] {value}"
                )

    print("\n=== Result ===")
    print(f"Potential dynamic class issues: {total}")

    if total == 0:
        print("No obvious runtime-generated utility names detected.")

    print("\nNote: Results are candidates for manual review, not confirmed failures.")

if __name__ == "__main__":
    main()
