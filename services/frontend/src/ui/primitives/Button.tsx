import type { ComponentProps } from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { twMerge } from 'tailwind-merge'

const buttonVariants = cva(
  'inline-flex min-h-11 items-center justify-center gap-2 rounded-[10px] px-4 py-2 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-55 active:opacity-85 sm:min-h-10 [&_svg]:size-[18px]',
  {
    variants: {
      variant: {
        primary: 'bg-primary text-primary-foreground hover:bg-primary-hover',
        secondary: 'bg-accent text-foreground hover:bg-accent/75',
        outline: 'border border-input hover:bg-muted',
        ghost: 'hover:bg-muted',
        danger: 'text-destructive hover:bg-destructive/10',
      },
    },
    defaultVariants: { variant: 'primary' },
  },
)

export function Button({
  variant,
  className,
  ...props
}: ComponentProps<'button'> & VariantProps<typeof buttonVariants>) {
  return (
    <button
      data-slot="button"
      className={twMerge(buttonVariants({ variant }), className)}
      {...props}
    />
  )
}
