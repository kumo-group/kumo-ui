
from pathlib import Path

path = Path("scripts/fix-data-table.py")
content = path.read_text(encoding="utf-8")

old = '''        match = re.search(
            r"import\\s*\\{([\\s\\S]*?)\\}\\s*from\\s*['\\"]@radix-ui/react-icons['\\"]",
            content,
        )
        if not match:
            raise RuntimeError(
                f"Expected Radix icon import not found: {path}"
            )
'''

new = '''        # Match only the import declaration from @radix-ui/react-icons.
        # Do not allow the expression to cross another import statement.
        match = re.search(
            r"(?m)^import\\s*\\{([^}]*)\\}\\s*from\\s*['\\"]@radix-ui/react-icons['\\"]\\s*;?",
            content,
        )
        if not match:
            # Already migrated by a previous partial execution.
            if re.search(
                r"(?m)^import\\s*\\{[^}]*\\}\\s*from\\s*['\\"]lucide-react['\\"]",
                content,
            ):
                continue

            raise RuntimeError(
                f"Expected Radix or Lucide icon import not found: {path}"
            )
'''

if old not in content:
    raise RuntimeError("Could not locate the expected original code block; no changes made.")

content = content.replace(old, new, 1)
path.write_text(content, encoding="utf-8")

print(f"Patched: {path}")
