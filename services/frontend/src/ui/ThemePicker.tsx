import { useSyncExternalStore } from 'react'
import { RadioGroup } from 'radix-ui'
import { Check, Monitor, Moon, Sun } from 'lucide-react'
import { chooseTheme, currentTheme, subscribe } from './preferences'

const choices = [
  { value: 'system', label: 'Системная', icon: Monitor },
  { value: 'light', label: 'Светлая', icon: Sun },
  { value: 'dark', label: 'Тёмная', icon: Moon },
] as const

function Preview({ dark }: { dark: boolean }) {
  return (
    <span
      aria-hidden
      data-preview={dark ? 'dark' : 'light'}
      className="absolute inset-0 flex flex-col gap-2 bg-background"
    >
      <span className="flex h-[28%] items-center gap-1 border-b bg-card px-[9%]">
        <span className="h-1 w-1/4 rounded-full bg-primary" />
        <span className="h-1 w-1/5 rounded-full bg-accent" />
        <span className="ml-auto size-2 rounded-full bg-primary" />
      </span>
      <span className="mx-[9%] grid flex-1 grid-cols-[1fr_2fr] gap-1.5">
        <span className="rounded-t bg-accent" />
        <span className="flex flex-col gap-1 rounded-t border border-b-0 bg-card p-[12%]">
          <span className="h-1 w-1/2 rounded-full bg-foreground" />
          <span className="h-1 w-full rounded-full bg-border" />
        </span>
      </span>
    </span>
  )
}

export function ThemePicker() {
  const appearance = useSyncExternalStore(subscribe, currentTheme)
  return (
    <RadioGroup.Root
      aria-label="Тема"
      value={appearance}
      onValueChange={(choice) => {
        if (choice === 'light' || choice === 'dark' || choice === 'system') chooseTheme(choice)
      }}
      className="grid grid-cols-3 gap-1.5 sm:gap-3"
    >
      {choices.map(({ value, label, icon: Icon }) => (
        <RadioGroup.Item
          key={value}
          value={value}
          className="group relative min-w-0 rounded-xl border border-input p-1 transition-colors hover:bg-muted data-[state=checked]:border-ring data-[state=checked]:ring-1 data-[state=checked]:ring-ring"
        >
          <span
            aria-hidden
            className="relative block h-14 overflow-hidden rounded-lg border sm:h-20"
          >
            <Preview dark={value === 'dark'} />
            {value === 'system' && (
              <span className="absolute inset-0 [clip-path:polygon(62%_0,100%_0,100%_100%,38%_100%)]">
                <Preview dark />
              </span>
            )}
          </span>
          <RadioGroup.Indicator className="absolute top-2 right-2 grid size-5 place-items-center rounded-full bg-primary text-primary-foreground ring-2 ring-card">
            <Check aria-hidden size={13} strokeWidth={3} />
          </RadioGroup.Indicator>
          <span className="flex items-center justify-center gap-1.5 py-1.5 text-[11px] font-medium sm:text-sm">
            <Icon aria-hidden className="hidden sm:inline" size={16} />
            {label}
          </span>
        </RadioGroup.Item>
      ))}
    </RadioGroup.Root>
  )
}
