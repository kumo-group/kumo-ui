from pathlib import Path

app = Path("apps/web/src/App.tsx")
source = app.read_text()

old_import = 'import { Search } from "@/components/search"'
new_import = 'import { Search as SearchButton } from "@/components/search"'

if old_import not in source:
    raise SystemExit("Expected Search component import not found.")

source = source.replace(old_import, new_import, 1)

old_element = "<Search />"
new_element = "<SearchButton />"

if source.count(old_element) != 1:
    raise SystemExit("Expected exactly one Search component element.")

source = source.replace(old_element, new_element, 1)

app.write_text(source)
print("Search import conflict fixed.")