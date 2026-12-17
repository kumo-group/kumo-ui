
#!/usr/bin/env python3
"""Add ConfigDrawer and persistent layout configuration to the Kumo UI demo."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps/web/src/App.tsx"
COMPONENTS = ROOT / "apps/web/src/components"

LAYOUT_PROVIDER = r'''import * as React from "react"

export type SidebarVariant = "sidebar" | "floating" | "inset"
export type SidebarCollapsible = "offcanvas" | "icon" | "none"
export type ContentLayout = "default" | "compact" | "full"

type LayoutConfig = {
  variant: SidebarVariant
  collapsible: SidebarCollapsible
  layout: ContentLayout
}

type LayoutContextValue = LayoutConfig & {
  setVariant: (value: SidebarVariant) => void
  setCollapsible: (value: SidebarCollapsible) => void
  setLayout: (value: ContentLayout) => void
  resetLayout: () => void
}

const STORAGE_KEY = "kumo-layout-config"

const DEFAULT_CONFIG: LayoutConfig = {
  variant: "sidebar",
  collapsible: "icon",
  layout: "default",
}

const LayoutContext = React.createContext<LayoutContextValue | null>(null)

function readConfig(): LayoutConfig {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return DEFAULT_CONFIG

    const value = JSON.parse(raw) as Partial<LayoutConfig>

    return {
      variant: ["sidebar", "floating", "inset"].includes(value.variant ?? "")
        ? value.variant!
        : DEFAULT_CONFIG.variant,
      collapsible: ["offcanvas", "icon", "none"].includes(value.collapsible ?? "")
        ? value.collapsible!
        : DEFAULT_CONFIG.collapsible,
      layout: ["default", "compact", "full"].includes(value.layout ?? "")
        ? value.layout!
        : DEFAULT_CONFIG.layout,
    }
  } catch {
    return DEFAULT_CONFIG
  }
}

export function LayoutProvider({ children }: { children: React.ReactNode }) {
  const [config, setConfig] = React.useState<LayoutConfig>(readConfig)

  const update = React.useCallback((next: LayoutConfig) => {
    setConfig(next)
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
    } catch {
      // Configuration remains available for the current session.
    }
  }, [])

  const setVariant = React.useCallback(
    (variant: SidebarVariant) => update({ ...config, variant }),
    [config, update]
  )

  const setCollapsible = React.useCallback(
    (collapsible: SidebarCollapsible) => update({ ...config, collapsible }),
    [config, update]
  )

  const setLayout = React.useCallback(
    (layout: ContentLayout) => update({ ...config, layout }),
    [config, update]
  )

  const resetLayout = React.useCallback(
    () => update(DEFAULT_CONFIG),
    [update]
  )

  const value = React.useMemo(
    () => ({
      ...config,
      setVariant,
      setCollapsible,
      setLayout,
      resetLayout,
    }),
    [config, setVariant, setCollapsible, setLayout, resetLayout]
  )

  return (
    <LayoutContext.Provider value={value}>
      {children}
    </LayoutContext.Provider>
  )
}

export function useLayout() {
  const context = React.useContext(LayoutContext)
  if (!context) {
    throw new Error("useLayout must be used within a LayoutProvider")
  }
  return context
}
'''

CONFIG_DRAWER = r'''import { useState } from "react"
import { RotateCcw, Settings2 } from "lucide-react"
import { Button } from "@kumo-group/ui/components/button"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@kumo-group/ui/components/sheet"
import {
  RadioGroup,
  RadioGroupItem,
} from "@kumo-group/ui/components/radio-group"
import { useTheme } from "@/components/theme-provider"
import { useLayout } from "@/components/layout-provider"
import { useSidebar } from "@kumo-group/ui/components/sidebar"

type Choice = {
  value: string
  label: string
  description?: string
}

function ChoiceGroup({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: Choice[]
  onChange: (value: string) => void
}) {
  return (
    <section className="space-y-3">
      <h3 className="text-sm font-medium">{label}</h3>
      <RadioGroup
        value={value}
        onValueChange={onChange}
        className="grid gap-2"
      >
        {options.map((option) => (
          <label
            key={option.value}
            className="flex cursor-pointer items-start gap-3 rounded-lg border p-3 transition-colors hover:bg-accent"
          >
            <RadioGroupItem value={option.value} className="mt-0.5" />
            <span className="grid gap-0.5">
              <span className="text-sm font-medium">{option.label}</span>
              {option.description && (
                <span className="text-xs text-muted-foreground">
                  {option.description}
                </span>
              )}
            </span>
          </label>
        ))}
      </RadioGroup>
    </section>
  )
}

export function ConfigDrawer() {
  const [open, setOpen] = useState(false)
  const { theme, setTheme } = useTheme()
  const {
    variant,
    collapsible,
    layout,
    setVariant,
    setCollapsible,
    setLayout,
    resetLayout,
  } = useLayout()
  const { setOpen: setSidebarOpen } = useSidebar()

  function resetAll() {
    setTheme("system")
    setSidebarOpen(true)
    resetLayout()
  }

  return (
    <>
      <Button
        variant="ghost"
        size="icon"
        aria-label="Open appearance settings"
        title="Appearance settings"
        onClick={() => setOpen(true)}
      >
        <Settings2 className="size-4" />
      </Button>

      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-md">
          <SheetHeader>
            <SheetTitle>Appearance</SheetTitle>
            <SheetDescription>
              Customize the appearance and layout of your workspace.
            </SheetDescription>
          </SheetHeader>

          <div className="space-y-7 px-4 pb-6">
            <ChoiceGroup
              label="Theme"
              value={theme}
              onChange={(value) => setTheme(value as "light" | "dark" | "system")}
              options={[
                { value: "system", label: "System", description: "Follow system preference" },
                { value: "light", label: "Light" },
                { value: "dark", label: "Dark" },
              ]}
            />

            <ChoiceGroup
              label="Sidebar style"
              value={variant}
              onChange={(value) => setVariant(value as typeof variant)}
              options={[
                { value: "sidebar", label: "Sidebar", description: "Standard sidebar appearance" },
                { value: "floating", label: "Floating", description: "Sidebar with spacing and rounded corners" },
                { value: "inset", label: "Inset", description: "Inset sidebar layout" },
              ]}
            />

            <ChoiceGroup
              label="Sidebar behavior"
              value={collapsible}
              onChange={(value) => setCollapsible(value as typeof collapsible)}
              options={[
                { value: "icon", label: "Icon", description: "Collapse to an icon rail" },
                { value: "offcanvas", label: "Offcanvas", description: "Hide the sidebar completely" },
                { value: "none", label: "None", description: "Keep the sidebar permanently expanded" },
              ]}
            />

            <ChoiceGroup
              label="Content layout"
              value={layout}
              onChange={(value) => setLayout(value as typeof layout)}
              options={[
                { value: "default", label: "Default", description: "Standard content spacing" },
                { value: "compact", label: "Compact", description: "Narrower content with tighter spacing" },
                { value: "full", label: "Full width", description: "Use the available content width" },
              ]}
            />

            <div className="flex items-center justify-between border-t pt-5">
              <Button variant="outline" onClick={resetAll}>
                <RotateCcw className="mr-2 size-4" />
                Reset all
              </Button>
              <Button variant="ghost" onClick={() => setOpen(false)}>
                Close
              </Button>
            </div>
          </div>
        </SheetContent>
      </Sheet>
    </>
  )
}
'''

def replace_once(source: str, old: str, new: str, description: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(
            f"{description}: expected exactly one matching block, found {count}. "
            "No App.tsx changes have been written."
        )
    return source.replace(old, new, 1)


def main():
    if not APP.exists():
        raise FileNotFoundError(APP)

    COMPONENTS.mkdir(parents=True, exist_ok=True)
    source = APP.read_text()

    source = replace_once(
        source,
        'import { TopNav } from "@/components/layout/top-nav"\n',
        'import { TopNav } from "@/components/layout/top-nav"\n'
        'import { LayoutProvider, useLayout } from "@/components/layout-provider"\n'
        'import { ConfigDrawer } from "@/components/config-drawer"\n',
        "App imports",
    )

    source = replace_once(
        source,
        '  const { isMobile, setOpenMobile } = useSidebar()\n',
        '  const { isMobile, setOpenMobile } = useSidebar()\n'
        '  const { variant, collapsible } = useLayout()\n',
        "SidebarNavigation layout configuration",
    )

    source = replace_once(
        source,
        '<Sidebar collapsible="icon">',
        '<Sidebar variant={variant} collapsible={collapsible}>',
        "Sidebar props",
    )

    source = replace_once(
        source,
        '}) {\n\n  return (\n    <SidebarInset>',
        '}) {\n  const { layout } = useLayout()\n\n  const contentClassName = {\n'
        '    default: "w-full p-6",\n'
        '    compact: "mx-auto w-full max-w-5xl p-4",\n'
        '    full: "w-full max-w-none p-6",\n'
        '  }[layout]\n\n'
        '  return (\n    <SidebarInset>',
        "DemoContent layout configuration",
    )

    source = replace_once(
        source,
        '        <div className="ml-auto">\n'
        '          <SearchButton />\n'
        '        </div>',
        '        <div className="ml-auto flex items-center gap-1">\n'
        '          <SearchButton />\n'
        '          <ConfigDrawer />\n'
        '        </div>',
        "Header actions",
    )

    source = replace_once(
        source,
        '<main className="flex flex-col gap-6 p-6">',
        '<main className={`flex flex-col gap-6 ${contentClassName}`}>',
        "Main content layout",
    )

    source = replace_once(
        source,
        '    <SearchProvider groups={commandGroups}>\n'
        '      <SidebarProvider defaultOpen={readSidebarState()}>\n'
        '        <SidebarNavigation active={active} onSelect={setActive} />\n'
        '        <DemoContent active={active} onSelect={setActive} />\n'
        '      </SidebarProvider>\n'
        '    </SearchProvider>',
        '    <SearchProvider groups={commandGroups}>\n'
        '      <LayoutProvider>\n'
        '        <SidebarProvider defaultOpen={readSidebarState()}>\n'
        '          <SidebarNavigation active={active} onSelect={setActive} />\n'
        '          <DemoContent active={active} onSelect={setActive} />\n'
        '        </SidebarProvider>\n'
        '      </LayoutProvider>\n'
        '    </SearchProvider>',
        "Provider integration",
    )

    # Write only after every App.tsx replacement has been verified.
    (COMPONENTS / "layout-provider.tsx").write_text(LAYOUT_PROVIDER)
    (COMPONENTS / "config-drawer.tsx").write_text(CONFIG_DRAWER)
    APP.write_text(source)

    print("ConfigDrawer implementation applied:")
    print(f"  {COMPONENTS / 'layout-provider.tsx'}")
    print(f"  {COMPONENTS / 'config-drawer.tsx'}")
    print(f"  {APP}")
    print("No package UI components or existing sidebar implementation changed.")


if __name__ == "__main__":
    main()
