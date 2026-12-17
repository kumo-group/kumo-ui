import * as React from "react"
import { Menu } from "lucide-react"
import { cn } from "@kumo-group/ui/lib/utils"
import { Button } from "@kumo-group/ui/components/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@kumo-group/ui/components/dropdown-menu"

export type TopNavLink = {
  title: string
  href: string
  isActive?: boolean
  disabled?: boolean
}

export type TopNavProps = React.ComponentProps<"nav"> & {
  links: TopNavLink[]
  onNavigate?: (link: TopNavLink) => void
}

export function TopNav({
  className,
  links,
  onNavigate,
  ...props
}: TopNavProps) {
  const handleNavigate = (
    event: React.MouseEvent<HTMLAnchorElement>,
    link: TopNavLink
  ) => {
    if (link.disabled) {
      event.preventDefault()
      return
    }

    if (onNavigate) {
      event.preventDefault()
      onNavigate(link)
    }
  }

  return (
    <>
      <DropdownMenu modal={false}>
        <DropdownMenuTrigger asChild>
          <Button
            size="icon"
            variant="outline"
            className="md:size-7 lg:hidden"
            aria-label="Toggle navigation menu"
          >
            <Menu />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent side="bottom" align="start">
          {links.map((link) => (
            <DropdownMenuItem
              key={`${link.title}-${link.href}`}
              disabled={link.disabled}
              asChild
            >
              <a
                href={link.href}
                aria-current={link.isActive ? "page" : undefined}
                aria-disabled={link.disabled || undefined}
                className={cn(
                  !link.isActive && "text-muted-foreground",
                  link.disabled && "pointer-events-none opacity-50"
                )}
                onClick={(event) => handleNavigate(event, link)}
              >
                {link.title}
              </a>
            </DropdownMenuItem>
          ))}
        </DropdownMenuContent>
      </DropdownMenu>

      <nav
        className={cn(
          "hidden items-center space-x-4 lg:flex xl:space-x-6",
          className
        )}
        {...props}
      >
        {links.map((link) => (
          <a
            key={`${link.title}-${link.href}`}
            href={link.href}
            aria-current={link.isActive ? "page" : undefined}
            aria-disabled={link.disabled || undefined}
            onClick={(event) => handleNavigate(event, link)}
            className={cn(
              "text-sm font-medium transition-colors hover:text-primary",
              !link.isActive && "text-muted-foreground",
              link.disabled && "pointer-events-none opacity-50"
            )}
          >
            {link.title}
          </a>
        ))}
      </nav>
    </>
  )
}
