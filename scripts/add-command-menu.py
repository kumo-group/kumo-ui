
from pathlib import Path
import json
import sys

ROOT = Path.cwd()
REGISTRY_FILE = ROOT / "registry" / "registry.json"
COMPONENT_DIR = ROOT / "registry" / "components" / "command-menu"
COMPONENT_FILE = COMPONENT_DIR / "command-menu.tsx"

COMPONENT_SOURCE = '''import * as React from "react"
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
  CommandShortcut,
} from "@kumo-group/ui/components/command"

export type CommandMenuItem = {
  id: string
  label: string
  value?: string
  keywords?: string[]
  disabled?: boolean
  icon?: React.ReactNode
  shortcut?: string
  onSelect: () => void
}

export type CommandMenuGroup = {
  id: string
  heading: string
  items: CommandMenuItem[]
}

export type CommandMenuProps = {
  open: boolean
  onOpenChange: (open: boolean) => void
  groups: CommandMenuGroup[]
  placeholder?: string
  emptyMessage?: string
  title?: string
  description?: string
}

function CommandMenu({
  open,
  onOpenChange,
  groups,
  placeholder = "Type a command or search...",
  emptyMessage = "No results found.",
  title = "Command Palette",
  description = "Search for a command to run...",
}: CommandMenuProps) {
  const handleSelect = React.useCallback(
    (item: CommandMenuItem) => {
      onOpenChange(false)
      item.onSelect()
    },
    [onOpenChange]
  )

  return (
    <CommandDialog
      modal
      open={open}
      onOpenChange={onOpenChange}
      title={title}
      description={description}
    >
      <CommandInput placeholder={placeholder} />
      <CommandList>
        <CommandEmpty>{emptyMessage}</CommandEmpty>
        {groups.map((group, index) => (
          <React.Fragment key={group.id}>
            {index > 0 && <CommandSeparator />}
            <CommandGroup heading={group.heading}>
              {group.items.map((item) => (
                <CommandItem
                  key={item.id}
                  value={item.value ?? item.label}
                  keywords={item.keywords}
                  disabled={item.disabled}
                  onSelect={() => handleSelect(item)}
                >
                  {item.icon}
                  <span>{item.label}</span>
                  {item.shortcut && (
                    <CommandShortcut>{item.shortcut}</CommandShortcut>
                  )}
                </CommandItem>
              ))}
            </CommandGroup>
          </React.Fragment>
        ))}
      </CommandList>
    </CommandDialog>
  )
}

export { CommandMenu }
'''

REGISTRY_ITEM = {
    "name": "command-menu",
    "type": "registry:component",
    "title": "Command Menu",
    "description": "Composable command palette with grouped commands.",
    "dependencies": ["@kumo-group/ui"],
    "files": [
        {
            "path": "components/command-menu/command-menu.tsx",
            "type": "registry:component",
            "target": "components/command-menu.tsx",
        }
    ],
}


def main():
    if not REGISTRY_FILE.is_file():
        sys.exit(f"Registry file not found: {REGISTRY_FILE}")

    registry = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    items = registry.get("items")

    if not isinstance(items, list):
        sys.exit("Invalid registry.json: expected an 'items' array.")

    existing = next(
        (item for item in items if item.get("name") == "command-menu"),
        None,
    )

    if existing is not None and existing != REGISTRY_ITEM:
        sys.exit(
            "Registry already contains a different 'command-menu' entry; "
            "refusing to overwrite it."
        )

    if COMPONENT_FILE.exists():
        current = COMPONENT_FILE.read_text(encoding="utf-8")
        if current != COMPONENT_SOURCE:
            sys.exit(
                f"Target already exists with different content: {COMPONENT_FILE}"
            )

    COMPONENT_DIR.mkdir(parents=True, exist_ok=True)

    if not COMPONENT_FILE.exists():
        COMPONENT_FILE.write_text(COMPONENT_SOURCE, encoding="utf-8")
        print(f"Created: {COMPONENT_FILE.relative_to(ROOT)}")
    else:
        print(f"Unchanged: {COMPONENT_FILE.relative_to(ROOT)}")

    if existing is None:
        items.append(REGISTRY_ITEM)
        REGISTRY_FILE.write_text(
            json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print("Updated: registry/registry.json")
    else:
        print("Unchanged: registry/registry.json")

    print("CommandMenu registry files are ready.")


if __name__ == "__main__":
    main()
