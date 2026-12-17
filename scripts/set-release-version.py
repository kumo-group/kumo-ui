
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.1.0"

updates = {
    "packages/theme/package.json": {
        "version": VERSION,
    },
    "packages/ui/package.json": {
        "version": VERSION,
        "dependencies": {
            "@kumo/theme": "workspace:^",
        },
    },
}

for filename, changes in updates.items():
    path = ROOT / filename
    data = json.loads(path.read_text())

    for key, value in changes.items():
        if key == "dependencies":
            data.setdefault("dependencies", {}).update(value)
        else:
            data[key] = value

    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )
    print(f"Updated {filename}")

print(f"Release version: {VERSION}")
