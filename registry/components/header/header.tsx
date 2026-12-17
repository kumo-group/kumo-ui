import * as React from "react"
import { cn } from "@kumo-group/ui/lib/utils"
import { Separator } from "@kumo-group/ui/components/separator"
import { SidebarTrigger } from "@kumo-group/ui/components/sidebar"

export type HeaderProps = React.ComponentProps<"header"> & {
  fixed?: boolean
  showSidebarTrigger?: boolean
}

export function Header({
  className,
  fixed = false,
  showSidebarTrigger = true,
  children,
  ...props
}: HeaderProps) {
  const [offset, setOffset] = React.useState(0)

  React.useEffect(() => {
    const onScroll = () => setOffset(window.scrollY)
    onScroll()
    window.addEventListener("scroll", onScroll, { passive: true })
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  const elevated = fixed && offset > 10

  return (
    <header
      data-slot="header"
      className={cn(
        "z-50 h-16",
        fixed && "sticky top-0 w-full",
        elevated ? "shadow" : "shadow-none",
        className
      )}
      {...props}
    >
      <div
        className={cn(
          "relative flex h-full items-center gap-3 p-4 sm:gap-4",
          elevated &&
            "after:absolute after:inset-0 after:-z-10 after:bg-background/20 after:backdrop-blur-lg"
        )}
      >
        {showSidebarTrigger && (
          <>
            <SidebarTrigger
              variant="outline"
              className="max-md:scale-125"
            />
            <Separator orientation="vertical" className="h-6" />
          </>
        )}
        {children}
      </div>
    </header>
  )
}
