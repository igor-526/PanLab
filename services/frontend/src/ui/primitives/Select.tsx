import type { ComponentProps } from 'react'
import { twMerge } from 'tailwind-merge'

export function Select({ className, ...props }: ComponentProps<'select'>) {
  return (
    <select
      data-slot="select"
      className={twMerge(
        'h-11 w-full min-w-0 rounded-[10px] border border-input bg-card px-3 text-base text-foreground hover:border-ring disabled:cursor-not-allowed disabled:opacity-55 sm:h-10 sm:text-sm',
        className,
      )}
      {...props}
    />
  )
}
