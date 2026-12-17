import * as React from "react"

import {
  CommandMenu,
  type CommandMenuGroup,
} from "@kumo-group/ui/components/command-menu"

type SearchContextValue = {
  open: boolean
  setOpen: React.Dispatch<React.SetStateAction<boolean>>
}

type SearchProviderProps = {
  children: React.ReactNode
  groups: CommandMenuGroup[]
  placeholder?: string
  emptyMessage?: string
}

const SearchContext = React.createContext<SearchContextValue | null>(null)

function isEditableTarget(target: EventTarget | null) {
  if (!(target instanceof HTMLElement)) {
    return false
  }

  if (target.isContentEditable) {
    return true
  }

  return target.closest(
    [
      "input",
      "textarea",
      "select",
      '[contenteditable]:not([contenteditable="false"])',
      '[role="textbox"]',
      '[role="combobox"]',
    ].join(", ")
  ) !== null
}

export function SearchProvider({
  children,
  groups,
  placeholder,
  emptyMessage,
}: SearchProviderProps) {
  const [open, setOpen] = React.useState(false)

  React.useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.repeat || event.altKey) {
        return
      }

      if (
        !(event.metaKey || event.ctrlKey) ||
        event.key.toLowerCase() !== "k"
      ) {
        return
      }

      if (isEditableTarget(event.target)) {
        return
      }

      event.preventDefault()
      setOpen((current) => !current)
    }

    document.addEventListener("keydown", handleKeyDown)

    return () => {
      document.removeEventListener("keydown", handleKeyDown)
    }
  }, [])

  const value = React.useMemo(
    () => ({ open, setOpen }),
    [open]
  )

  return (
    <SearchContext.Provider value={value}>
      {children}
      <CommandMenu
        open={open}
        onOpenChange={setOpen}
        groups={groups}
        placeholder={placeholder}
        emptyMessage={emptyMessage}
      />
    </SearchContext.Provider>
  )
}

export function useSearch() {
  const context = React.useContext(SearchContext)

  if (!context) {
    throw new Error("useSearch must be used within a SearchProvider")
  }

  return context
}
