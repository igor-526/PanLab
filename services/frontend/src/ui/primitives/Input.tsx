import type { ComponentProps } from 'react'
import { twMerge } from 'tailwind-merge'

export function Input({ className, ...props }: ComponentProps<'input'>) {
  return (
    <input
      data-slot="input"
      className={twMerge(
        'h-11 w-full min-w-0 rounded-[10px] border border-input bg-card px-3 text-base text-foreground placeholder:text-muted-foreground hover:border-ring disabled:cursor-not-allowed disabled:opacity-55 aria-invalid:border-destructive sm:h-10 sm:text-sm',
        className,
      )}
      {...props}
    />
  )
}
