import type { RefObject } from 'react'
import { ChevronDown, Pencil, Trash2 } from 'lucide-react'
import { Popover } from 'radix-ui'
import { Button } from '@/ui/primitives/Button'
import type { PresetSummary } from '../services/presets'

interface Props {
  trigger: RefObject<HTMLButtonElement | null>
  open: boolean
  onOpenChange: (open: boolean) => void
  active?: PresetSummary
  items: PresetSummary[]
  loading: boolean
  error?: string
  retry: () => void
  disabled: boolean
  canSave: boolean
  select: (preset: PresetSummary) => void
  create: () => void
  rename: (preset: PresetSummary) => void
  remove: (preset: PresetSummary) => void
}

export function PresetPicker({
  trigger,
  open,
  onOpenChange,
  active,
  items,
  loading,
  error,
  retry,
  disabled,
  canSave,
  select,
  create,
  rename,
  remove,
}: Props) {
  return (
    <Popover.Root open={open} onOpenChange={onOpenChange}>
      <Popover.Trigger asChild>
        <Button
          ref={trigger}
          type="button"
          variant="outline"
          disabled={disabled}
          aria-label={active ? 'Пресеты: ' + active.name : 'Пресеты'}
          className="min-w-0 max-w-36 shrink-0 gap-1 px-2"
        >
          <span className="truncate">{active?.name ?? 'Пресеты'}</span>
          <ChevronDown aria-hidden className="shrink-0" />
        </Button>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          aria-label="Пресеты воркспейса"
          align="end"
          sideOffset={4}
          collisionPadding={8}
          className="z-30 w-64 max-w-[calc(100vw-1rem)] max-h-[var(--radix-popover-content-available-height)] overflow-y-auto rounded-xl border bg-card p-1 shadow-xl"
        >
          {loading && (
            <p role="status" className="p-2 text-sm text-muted-foreground">
              Загрузка пресетов…
            </p>
          )}
          {error && (
            <p role="alert" className="p-2 text-sm text-destructive">
              {error}{' '}
              <Button variant="ghost" onClick={retry}>
                Повторить
              </Button>
            </p>
          )}
          <ul aria-label="Сохранённые пресеты" className="grid gap-1">
            {items.map((item) => (
              <li key={item.uuid} className="flex items-center gap-1">
                <Button
                  type="button"
                  variant={active?.uuid === item.uuid ? 'secondary' : 'ghost'}
                  aria-pressed={active?.uuid === item.uuid}
                  className="min-w-0 flex-1 justify-start px-2 text-left"
                  title={item.name}
                  onClick={() => select(item)}
                >
                  <span className="truncate">{item.name}</span>
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  className="shrink-0 px-2 [&_svg]:size-4"
                  title="Переименовать"
                  aria-label={'Переименовать пресет ' + item.name}
                  onClick={() => rename(item)}
                >
                  <Pencil aria-hidden />
                </Button>
                <Button
                  type="button"
                  variant="danger"
                  className="shrink-0 px-2 [&_svg]:size-4"
                  title="Удалить"
                  aria-label={'Удалить пресет ' + item.name}
                  onClick={() => remove(item)}
                >
                  <Trash2 aria-hidden />
                </Button>
              </li>
            ))}
            <li className="border-t">
              <Button
                type="button"
                variant="ghost"
                className="w-full justify-start px-2"
                disabled={!canSave}
                onClick={create}
              >
                Сохранить пресет
              </Button>
            </li>
          </ul>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  )
}
