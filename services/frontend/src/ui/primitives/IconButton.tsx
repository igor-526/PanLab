import type { ComponentProps, ReactNode } from 'react'
import { Tooltip } from 'radix-ui'
import { Button } from './Button'

/** Кнопка со значком: подсказка показывается при наведении и фокусе и служит доступным именем. */
export function IconButton({
  label,
  children,
  ...props
}: { label: string; children: ReactNode } & Omit<ComponentProps<typeof Button>, 'children'>) {
  return (
    <Tooltip.Provider delayDuration={300}>
      <Tooltip.Root>
        <Tooltip.Trigger asChild>
          <Button variant="outline" aria-label={label} className="min-w-11 px-2" {...props}>
            {children}
          </Button>
        </Tooltip.Trigger>
        <Tooltip.Portal>
          <Tooltip.Content
            sideOffset={5}
            collisionPadding={8}
            className="z-40 rounded-lg border bg-card px-3 py-2 text-sm text-foreground shadow-lg"
          >
            {label}
          </Tooltip.Content>
        </Tooltip.Portal>
      </Tooltip.Root>
    </Tooltip.Provider>
  )
}
