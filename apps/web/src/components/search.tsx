import type { ComponentProps } from "react"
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
