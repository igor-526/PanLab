import { useLayoutEffect, useRef, useState, type ReactElement } from 'react'
import { Check } from 'lucide-react'
import { Popover } from 'radix-ui'
import type { Dictionary, Value } from '@/types/table'
import { Button } from '@/ui/primitives/Button'

type Selection = string[] | null
interface Props {
  column: Dictionary
  disabled?: boolean
  selected: Selection
  save: (value: Value) => Promise<void>
  refresh: () => void
  trigger: ReactElement
  decorateTrigger: (element: ReactElement) => ReactElement
}

export function DictionaryEditor({
  column,
  selected,
  disabled,
  save,
  refresh,
  trigger,
  decorateTrigger,
}: Props) {
  const [draft, setDraft] = useState<string[]>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [draftLabels, setDraftLabels] = useState<Record<string, string>>({})
  const sending = useRef(false)
  const focusAfterMove = useRef<HTMLButtonElement>(null)
  useLayoutEffect(() => {
    const button = focusAfterMove.current
    if (button) {
      focusAfterMove.current = null
      button.focus({ preventScroll: true })
    }
  }, [draft])
  const marked = new Set(draft)
  const chosen: Dictionary['options'] = []
  const others: Dictionary['options'] = []
  for (const option of column.options) {
    if (marked.has(option.uuid)) chosen.push(option)
    else others.push(option)
  }
  const available = new Set(column.options.map(({ uuid }) => uuid))
  const unavailable = [...marked]
    .filter((uuid) => !available.has(uuid))
    .map((uuid) => ({
      uuid,
      label: draftLabels[uuid] ?? 'Удалённый вариант',
      unavailable: true,
    }))
  const ordered = [...chosen, ...unavailable, ...others]
  const stale = unavailable.length > 0

  function close() {
    setDraft(undefined)
    setError('')
  }

  async function apply(next: string[]) {
    if (disabled || sending.current) return
    const set = new Set(next)
    if ((selected?.length ?? 0) === set.size && selected?.every((id) => set.has(id)) !== false) {
      close()
      return
    }
    const ordered = column.options.filter(({ uuid }) => set.has(uuid)).map(({ uuid }) => uuid)
    if (ordered.length !== set.size) {
      setError('Снимите отметки с удалённых вариантов перед сохранением.')
      return
    }
    sending.current = true
    setDraft(next)
    setBusy(true)
    setError('')
    try {
      await save(ordered.length ? ordered : null)
      close()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось сохранить выбор')
    } finally {
      sending.current = false
      setBusy(false)
    }
  }

  function dismiss() {
    if (column.multiple && draft) void apply(draft)
    else if (!error) close()
  }

  return (
    <Popover.Root
      open={draft !== undefined && !busy}
      onOpenChange={(open) => {
        if (sending.current || (open && disabled)) return
        if (open) {
          setDraftLabels(Object.fromEntries(column.options.map(({ uuid, label }) => [uuid, label])))
          setDraft(selected ?? [])
        } else dismiss()
      }}
    >
      {decorateTrigger(
        <Popover.Trigger
          asChild
          aria-disabled={disabled || busy}
          aria-busy={busy}
          tabIndex={disabled ? -1 : undefined}
        >
          {trigger}
        </Popover.Trigger>,
      )}
      <Popover.Portal>
        <Popover.Content
          data-table-editor
          onInteractOutside={(event) => {
            if (event.target instanceof Element && event.target.closest('[data-workspace-switch]'))
              event.preventDefault()
          }}
          aria-label={column.title}
          collisionPadding={8}
          sideOffset={4}
          className="z-30 grid max-h-[min(60dvh,var(--radix-popover-content-available-height))] w-64 max-w-[90vw] gap-1 overflow-auto rounded-xl border bg-card p-2 text-left text-foreground shadow-xl"
          onKeyDown={(event) => {
            if (event.key !== 'Tab' || event.ctrlKey || event.metaKey || event.altKey) return
            const buttons = event.currentTarget.querySelectorAll('button:not(:disabled)')
            const edge = buttons[event.shiftKey ? 0 : buttons.length - 1]
            if (edge ? event.target !== edge : event.target !== event.currentTarget) return
            // Radix зацикливает Tab в Popover. На границе завершаем выбор и возвращаем фокус ячейке.
            event.preventDefault()
            event.stopPropagation()
            dismiss()
          }}
          onEscapeKeyDown={(event) => {
            event.preventDefault()
            close()
          }}
        >
          {marked.size === 0 && (
            <p className="px-2 py-1 text-sm text-muted-foreground">Не выбрано</p>
          )}
          <ul
            aria-label="Варианты"
            className="grid gap-1"
            onKeyDown={(event) => {
              if (!['ArrowUp', 'ArrowDown', 'Home', 'End'].includes(event.key)) return
              const buttons = [...event.currentTarget.querySelectorAll('button')]
              const current = buttons.findIndex((button) => button === event.target)
              if (current < 0) return
              event.preventDefault()
              const next =
                event.key === 'Home'
                  ? 0
                  : event.key === 'End'
                    ? buttons.length - 1
                    : current + (event.key === 'ArrowUp' ? -1 : 1)
              buttons[Math.max(0, Math.min(buttons.length - 1, next))]?.focus()
            }}
          >
            {ordered.map((option) => {
              const { uuid, label } = option
              const unavailable = 'unavailable' in option
              const active = marked.has(uuid)
              return (
                <li key={uuid}>
                  <Button
                    type="button"
                    variant={active ? 'secondary' : 'ghost'}
                    aria-pressed={active}
                    disabled={disabled}
                    className="w-full justify-start px-2 text-left wrap-anywhere"
                    onClick={(event) => {
                      if (!column.multiple) void apply(active ? [] : [uuid])
                      else {
                        if (document.activeElement === event.currentTarget)
                          focusAfterMove.current = event.currentTarget
                        if (!active) setDraftLabels((labels) => ({ ...labels, [uuid]: label }))
                        setDraft(
                          active ? (draft ?? []).filter((id) => id !== uuid) : [...marked, uuid],
                        )
                        setError('')
                      }
                    }}
                  >
                    <span className="grid size-5 shrink-0 place-items-center" aria-hidden="true">
                      {active && <Check />}
                    </span>
                    {label}
                    {unavailable ? ' (удалён)' : ''}
                  </Button>
                </li>
              )
            })}
          </ul>
          {error && (
            <div role="alert" className="grid gap-1 px-2 text-sm text-destructive">
              <p>{error}</p>
              <div className="flex flex-wrap gap-1">
                <Button type="button" variant="ghost" className="px-2 underline" onClick={refresh}>
                  Обновить таблицу
                </Button>
                {!stale && (
                  <Button
                    type="button"
                    variant="ghost"
                    className="px-2 underline"
                    disabled={disabled}
                    onClick={() => void apply(draft ?? [])}
                  >
                    Повторить
                  </Button>
                )}
              </div>
            </div>
          )}
          {!ordered.length && (
            <p className="px-2 py-1 text-sm text-muted-foreground">
              В справочнике пока нет вариантов.
            </p>
          )}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  )
}
