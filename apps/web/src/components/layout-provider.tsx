import * as React from "react"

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
