import * as React from "react"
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
