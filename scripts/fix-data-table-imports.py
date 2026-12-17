
from pathlib import Path

path = Path("packages/ui/src/components/data-table/view-options.tsx")
content = path.read_text(encoding="utf-8")

broken = "} from 'lucide-react'import { type Table }"
fixed = "} from 'lucide-react'\nimport { type Table }"

if broken not in content:
    if fixed in content:
        print("Already fixed.")
    else:
        raise RuntimeError("Expected broken import sequence not found; no changes made.")
else:
    content = content.replace(broken, fixed, 1)
    path.write_text(content, encoding="utf-8")
    print(f"Fixed: {path}")
