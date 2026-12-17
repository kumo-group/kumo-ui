
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

APP = ROOT / "apps/web/src/App.tsx"
REGISTRY_COMMAND_MENU = ROOT / "registry/components/command-menu/command-menu.tsx"

COMPONENTS = ROOT / "apps/web/src/components"
COMMAND_MENU = COMPONENTS / "command-menu.tsx"
SEARCH_PROVIDER = COMPONENTS / "search-provider.tsx"
SEARCH_BUTTON = COMPONENTS / "search.tsx"


def fail(message):
    raise SystemExit(f"ERROR: {message}")


def replace_once(source, old, new, description):
    count = source.count(old)
    if count != 1:
        fail(f"{description}: expected one match, found {count}")
    return source.replace(old, new, 1)


def main():
    if not APP.is_file():
        fail(f"App.tsx not found: {APP}")

    if not REGISTRY_COMMAND_MENU.is_file():
        fail(f"Registry CommandMenu not found: {REGISTRY_COMMAND_MENU}")

    app_source = APP.read_text()
    command_menu_source = REGISTRY_COMMAND_MENU.read_text()

    # Validate the Registry component.
    for marker in (
        "export type CommandMenuGroup",
        "export type CommandMenuItem",
        "export { CommandMenu }",
    ):
        if marker not in command_menu_source:
            fail(f"Registry CommandMenu is missing: {marker}")

    # Validate the application source before changing anything.
    for marker in (
        'import { useState } from "react"',
        'function DemoContent() {',
        '  const [active, setActive] = useState("Overview")',
        'export function App() {',
        "function SidebarNavigation(",
    ):
        if marker not in app_source:
            fail(f"Unexpected App.tsx structure: missing {marker!r}")

    if "@/components/search-provider" in app_source:
        fail("SearchProvider appears to be already integrated. Inspect App.tsx first.")

    # Add application-level imports.
    updated_app = replace_once(
        app_source,
        'import { useState } from "react"',
        '''import { useState } from "react"
import { SearchProvider } from "@/components/search-provider"
import { Search } from "@/components/search"
import { useTheme } from "@/components/theme-provider"
import type { CommandMenuGroup } from "@/components/command-menu"''',
        "Add imports",
    )

    # DemoContent receives the active navigation item from App.
    updated_app = replace_once(
        updated_app,
        'function DemoContent() {\n  const [active, setActive] = useState("Overview")',
        'function DemoContent({ active }: { active: string }) {',
        "Update DemoContent props",
    )

    # Replace the existing shortcut hint with the Search button.
    updated_app, count = re.subn(
        r'<div className="ml-auto text-xs text-muted-foreground">\s*'
        r'Press Ctrl/Cmd \+ B\s*</div>',
        '<div className="ml-auto"><Search /></div>',
        updated_app,
        count=1,
    )

    if count != 1:
        fail("Could not find the Ctrl/Cmd + B hint in DemoContent.")

    # Replace the App component.
    app_component_pattern = (
        r'export function App\(\) \{\s*'
        r'const \[active, setActive\] = useState\("Overview"\)\s*'
        r'return \(\s*'
        r'<SidebarProvider defaultOpen=\{readSidebarState\(\)\}>\s*'
        r'<SidebarNavigation active=\{active\} onSelect=\{setActive\} />\s*'
        r'<DemoContent />\s*'
        r'</SidebarProvider>\s*'
        r'\)\s*'
        r'\}'
    )

    replacement = '''export function App() {
  const [active, setActive] = useState("Overview")
  const { setTheme } = useTheme()

  const commandGroups: CommandMenuGroup[] = [
    {
      id: "navigation",
      heading: "Navigation",
      items: navigation.map((item) => ({
        id: `navigate-${item.title.toLowerCase()}`,
        label: item.title,
        keywords: [item.title, "navigation"],
        icon: <item.icon className="size-4" />,
        onSelect: () => setActive(item.title),
      })),
    },
    {
      id: "appearance",
      heading: "Appearance",
      items: [
        {
          id: "theme-light",
          label: "Light theme",
          keywords: ["theme", "appearance", "light"],
          onSelect: () => setTheme("light"),
        },
        {
          id: "theme-dark",
          label: "Dark theme",
          keywords: ["theme", "appearance", "dark"],
          onSelect: () => setTheme("dark"),
        },
        {
          id: "theme-system",
          label: "System theme",
          keywords: ["theme", "appearance", "system"],
          onSelect: () => setTheme("system"),
        },
      ],
    },
  ]

  return (
    <SearchProvider groups={commandGroups}>
      <SidebarProvider defaultOpen={readSidebarState()}>
        <SidebarNavigation active={active} onSelect={setActive} />
        <DemoContent active={active} />
      </SidebarProvider>
    </SearchProvider>
  )
}'''

    updated_app, count = re.subn(
        app_component_pattern,
        lambda _: replacement,
        updated_app,
        count=1,
    )

    if count != 1:
        fail("Could not safely replace the existing App component.")

    # Application-level SearchProvider.
    search_provider_source = '''import * as React from "react"

import {
  CommandMenu,
  type CommandMenuGroup,
} from "@/components/command-menu"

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
'''

    # Application-level Search button.
    search_button_source = '''import type { ComponentProps } from "react"
import { Search as SearchIcon } from "lucide-react"

import { useSearch } from "@/components/search-provider"

type SearchProps = ComponentProps<"button"> & {
  placeholder?: string
}

export function Search({
  className,
  onClick,
  placeholder = "Search commands...",
  type,
  ...props
}: SearchProps) {
  const { setOpen } = useSearch()

  return (
    <button
      {...props}
      type={type ?? "button"}
      aria-keyshortcuts="Meta+K Control+K"
      onClick={(event) => {
        onClick?.(event)

        if (!event.defaultPrevented) {
          setOpen(true)
        }
      }}
      className={[
        "inline-flex h-9 items-center gap-2 rounded-md border",
        "bg-background px-3 text-sm text-muted-foreground shadow-sm",
        "transition-colors hover:bg-accent hover:text-accent-foreground",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
        className,
      ]
        .filter(Boolean)
        .join(" ")}
    >
      <SearchIcon className="size-4" />
      <span>{placeholder}</span>
      <kbd className="ml-2 hidden rounded border bg-muted px-1.5 py-0.5 font-mono text-[10px] sm:inline-block">
        ⌘ K
      </kbd>
    </button>
  )
}
'''

    # All validation is complete. Write the files.
    COMPONENTS.mkdir(parents=True, exist_ok=True)

    COMMAND_MENU.write_text(command_menu_source)
    SEARCH_PROVIDER.write_text(search_provider_source)
    SEARCH_BUTTON.write_text(search_button_source)
    APP.write_text(updated_app)

    print("SearchProvider implementation completed.")
    print("Updated files:")
    for path in (
        COMMAND_MENU,
        SEARCH_PROVIDER,
        SEARCH_BUTTON,
        APP,
    ):
        print(f"  {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
