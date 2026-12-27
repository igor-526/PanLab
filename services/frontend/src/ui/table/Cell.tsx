import { useEffect, useRef, useState, type CSSProperties, type ReactElement } from 'react'
import { Check, X } from 'lucide-react'
import { Popover, Tooltip } from 'radix-ui'
import { useForm } from 'react-hook-form'
import { formatDateTime, toLocal, toUTC } from '@/lib/dateTime'
import { formatCellValue } from '@/lib/cellValue'
import type { Column, Dictionary, FormulaIssue, Value, FieldType } from '@/types/table'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'
import { DictionaryEditor } from './DictionaryEditor'

export function styleFor(style: Column['header']): CSSProperties {
  return {
    fontStyle: style.italic ? 'italic' : 'normal',
    fontWeight: style.bold ? 700 : 400,
    textAlign: style.align,
    textDecoration: style.underline ? 'underline' : 'none',
  }
}

export function Hint({
  hint,
  children,
  full,
}: {
  hint: string
  children: ReactElement
  full?: string
}) {
  return (
    <Tooltip.Root>
      <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
      {(hint || full) && (
        <Tooltip.Portal>
          <Tooltip.Content
            collisionPadding={8}
            sideOffset={5}
            className="z-40 grid max-h-[60vh] max-w-[min(24rem,90vw)] gap-1 overflow-auto rounded-lg border bg-card px-3 py-2 text-sm wrap-anywhere whitespace-pre-wrap text-foreground shadow-lg"
          >
            {full && <span>{full}</span>}
            {hint && <span className="text-muted-foreground">{hint}</span>}
          </Tooltip.Content>
        </Tooltip.Portal>
      )}
    </Tooltip.Root>
  )
}

function temporal(type: FieldType) {
  return type === 'date' || type === 'time' || type === 'datetime'
}
function source(type: FieldType, value: Value) {
  if (value === null) return ''
  if (temporal(type)) return toLocal(type, String(value))
  return type === 'decimal' ? String(value).replace('.', ',') : String(value)
}
function parse(type: FieldType, raw: string) {
  if (!raw) return null
  if (temporal(type)) return toUTC(type, raw)
  if (type === 'text') return raw
  const number = Number(raw.trim().replace(',', '.'))
  if (type === 'integer' && (!/^[+-]?\d+$/.test(raw.trim()) || !Number.isSafeInteger(number)))
    throw new Error('Введите целое число')
  if (!/^[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)$/.test(raw.trim()) || !Number.isFinite(number))
    throw new Error('Введите число')
  return number
}

interface Props {
  column: Column
  value: Value
  issue?: FormulaIssue
  disabled?: boolean
  onSave?: (value: Value) => Promise<void>
  refresh: () => void
}
type Fields = { raw: string; date: string; time: string }
function Editor({
  column,
  initial,
  save,
  close,
  refresh,
  disabled,
}: {
  column: Column
  initial: string
  disabled?: boolean
  save: Props['onSave']
  close: () => void
  refresh: () => void
}) {
  const { type } = column
  const [date, time] = initial.split('T')
  const {
    register,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<Fields>({
    defaultValues: { date, time: type === 'time' ? initial : time, raw: initial },
  })
  const form = useRef<HTMLFormElement>(null)
  const sending = useRef(false)
  const [error, setError] = useState('')
  const submit = handleSubmit(async (fields) => {
    if (disabled || sending.current) return
    sending.current = true
    try {
      const raw =
        type === 'date'
          ? fields.date
          : type === 'time'
            ? fields.time
            : type === 'datetime'
              ? fields.date || fields.time
                ? fields.date + 'T' + fields.time
                : ''
              : fields.raw
      if (raw !== initial) {
        if (!save) throw new Error('Изменение недоступно')
        const next = parse(type, raw)
        await save(next)
      }
      close()
    } catch (e) {
      sending.current = false
      setError((e as Error).message)
    }
  })
  useEffect(() => {
    function outside(e: PointerEvent) {
      if (
        form.current &&
        e.target instanceof Node &&
        !form.current.contains(e.target) &&
        !(e.target instanceof Element && e.target.closest('[data-workspace-switch]')) &&
        !sending.current
      )
        form.current.requestSubmit()
    }
    if (disabled) return
    document.addEventListener('pointerdown', outside, true)
    return () => document.removeEventListener('pointerdown', outside, true)
  }, [disabled])
  const calendar = temporal(type)
  const content = (
    <form
      ref={form}
      data-table-editor
      onSubmit={submit}
      onInvalid={() => setError('Проверьте дату и время')}
      onKeyDown={(e) => {
        if (e.key === 'Escape' && !sending.current) {
          e.preventDefault()
          close()
        }
      }}
      className={calendar ? 'grid gap-3' : 'w-full bg-card p-1'}
    >
      <fieldset
        disabled={disabled || isSubmitting}
        className={calendar ? 'grid gap-3' : 'flex min-w-0 items-center'}
      >
        {calendar ? (
          <>
            {type !== 'time' && (
              <label>
                Дата
                <Input type="date" min="0001-01-01" max="9999-12-31" {...register('date')} />
              </label>
            )}
            {type !== 'date' && (
              <label>
                Время
                <Input type="time" {...register('time')} />
              </label>
            )}
            <Button>Сохранить</Button>
          </>
        ) : (
          <>
            <Input
              autoFocus
              aria-label={column.title}
              {...register('raw')}
              inputMode={type === 'text' ? 'text' : type === 'integer' ? 'numeric' : 'decimal'}
            />
            <Button className="shrink-0 px-2 text-success" aria-label="Сохранить" variant="ghost">
              <Check />
            </Button>
          </>
        )}
      </fieldset>
      {error && (
        <div role="alert" className="rounded bg-card p-1 text-xs wrap-anywhere text-destructive">
          {error}{' '}
          <button type="button" className="underline" onClick={refresh}>
            Обновить таблицу
          </button>
        </div>
      )}
    </form>
  )
  return calendar ? (
    <Popover.Root open>
      <Popover.Anchor asChild>
        <div className="truncate p-3">{initial.replace('T', ' ') || column.title}</div>
      </Popover.Anchor>
      <Popover.Portal>
        <Popover.Content
          aria-label={column.title}
          collisionPadding={8}
          sideOffset={4}
          onInteractOutside={(e) => e.preventDefault()}
          onEscapeKeyDown={(e) => {
            e.preventDefault()
            if (!sending.current) close()
          }}
          className="z-30 w-60 rounded-xl border bg-card p-4 text-foreground shadow-xl"
        >
          {content}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  ) : (
    content
  )
}

const cellButton =
  'block min-h-12 min-w-0 flex-1 overflow-hidden px-3 py-2 -outline-offset-2 aria-disabled:cursor-default [&:not([aria-disabled=true])]:hover:bg-ring/10'

function DictionaryCell({
  column,
  value,
  onSave,
  refresh,
  disabled,
}: Props & { column: Dictionary }) {
  const selected = Array.isArray(value) ? value : null
  const first = column.options.find(({ uuid }) => selected?.includes(uuid))?.label ?? 'Не выбрано'
  const count = (selected?.length ?? 0) - 1
  const suffix = count > 0 ? ' (+' + count + ')' : ''
  const label = useRef<HTMLSpanElement>(null)
  const [clipped, setClipped] = useState(false)
  useEffect(() => {
    const element = label.current
    if (!element || typeof ResizeObserver === 'undefined') return
    const measure = () => setClipped(element.scrollWidth > element.clientWidth)
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    measure()
    return () => observer.disconnect()
  }, [first, suffix, column.cell.bold, column.cell.italic])
  const text = (
    <span className="inline-flex max-w-full items-baseline gap-1 align-middle">
      <span className="min-w-0 truncate" ref={label}>
        {first}
      </span>
      {suffix && <span className="shrink-0">{suffix}</span>}
    </span>
  )
  const hint = (element: ReactElement) => (
    <Hint hint={column.cell.hint} full={clipped ? first : undefined}>
      {element}
    </Hint>
  )
  return onSave ? (
    <DictionaryEditor
      column={column}
      disabled={disabled}
      selected={selected}
      save={onSave}
      refresh={refresh}
      decorateTrigger={hint}
      trigger={
        <button
          type="button"
          aria-label={column.title + ', ' + first + suffix}
          className={cellButton}
          style={styleFor(column.cell)}
        >
          {text}
        </button>
      }
    />
  ) : (
    hint(
      <div
        className="min-w-0 flex-1 px-3 py-2"
        style={styleFor(column.cell)}
        tabIndex={column.cell.hint || clipped ? 0 : undefined}
      >
        {text}
      </div>,
    )
  )
}

export function Cell(props: Props) {
  const { column, issue, value } = props
  if (column.formula)
    return (
      <Hint hint={column.cell.hint}>
        <div
          className="min-w-0 flex-1 px-3 py-2 wrap-anywhere"
          style={styleFor(column.cell)}
          tabIndex={column.cell.hint ? 0 : undefined}
        >
          {issue ? (
            <span className="inline-block rounded-md bg-card px-1 text-sm">
              <strong
                className={issue.kind === 'error' ? 'text-destructive' : 'text-muted-foreground'}
              >
                {issue.kind === 'error' ? 'Ошибка' : 'Пусто'}
              </strong>{' '}
              <span className="text-foreground">{issue.message}</span>
            </span>
          ) : (
            formatCellValue(column.type, value)
          )}
        </div>
      </Hint>
    )
  return props.column.type === 'dictionary' ? (
    <DictionaryCell {...props} column={props.column} />
  ) : (
    <ScalarCell {...props} />
  )
}

function ScalarCell({ column, value, onSave, refresh, disabled }: Props) {
  const { type, cell } = column
  const [initial, edit] = useState<string>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [clipped, setClipped] = useState(false)
  const label = useRef<HTMLSpanElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const shown =
    temporal(type) && value !== null ? formatDateTime(type, String(value)) : source(type, value)
  useEffect(() => {
    const el = label.current
    if (!el || type !== 'text' || typeof ResizeObserver === 'undefined') return
    const measure = () => setClipped(el.scrollWidth > el.clientWidth)
    const observer = new ResizeObserver(measure)
    observer.observe(el)
    measure()
    return () => observer.disconnect()
  }, [type, shown, initial, cell.bold, cell.italic])
  if (initial !== undefined)
    return (
      <Editor
        column={column}
        initial={initial}
        save={onSave}
        disabled={disabled}
        refresh={refresh}
        close={() => {
          edit(undefined)
          if (document.activeElement === document.body)
            requestAnimationFrame(() => {
              if (document.activeElement === document.body)
                trigger.current?.focus({ preventScroll: true })
            })
        }}
      />
    )
  async function start() {
    if (!onSave || busy || disabled) return
    if (type !== 'boolean') return edit(source(type, value))
    setBusy(true)
    setError('')
    try {
      await onSave(!value)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      <Hint hint={cell.hint} full={clipped ? shown : undefined}>
        <button
          ref={trigger}
          type="button"
          aria-label={
            column.title +
            (type === 'boolean'
              ? ', ' + (value === null ? 'не указано' : value ? 'да' : 'нет')
              : shown
                ? ', ' + shown
                : '')
          }
          disabled={disabled}
          aria-disabled={!onSave || busy || disabled}
          aria-busy={busy}
          onClick={start}
          className={cellButton}
          style={styleFor(cell)}
        >
          <span className="block truncate" ref={label}>
            {type === 'boolean' ? (
              value === null ? null : value ? (
                <Check className="inline rounded bg-card text-success" size={21} />
              ) : (
                <X size={21} className="inline rounded bg-card text-destructive" />
              )
            ) : (
              shown
            )}
          </span>
        </button>
      </Hint>
      {error && (
        <div role="alert" className="bg-card text-destructive">
          {error} <button onClick={refresh}>Обновить таблицу</button>
        </div>
      )}
    </>
  )
}
