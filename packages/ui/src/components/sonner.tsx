'use client'

import * as React from 'react'
import { Toaster as Sonner, type ToasterProps } from 'sonner'

function Toaster({
  theme = 'system',
  className,
  style,
  ...props
}: ToasterProps) {
  return (
    <Sonner
      theme={theme}
      className={className}
      style={{
        '--normal-bg': 'var(--popover)',
        '--normal-text': 'var(--popover-foreground)',
        '--normal-border': 'var(--border)',
        ...style,
      } as React.CSSProperties}
      {...props}
    />
  )
}

export { Toaster }
