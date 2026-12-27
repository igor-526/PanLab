import { Check, ChevronDown, Plus } from 'lucide-react'
import { DropdownMenu as Menu } from 'radix-ui'
import { formatCellValue } from '@/lib/cellValue'
import type { Column, Total } from '@/types/table'
import { totalFunctions, type TotalFunction, type TotalRule } from '@/types/tableQuery'

const labels: Record<TotalFunction, string> = {
  sum: 'Сумма',
  avg: 'Среднее',
  min: 'Минимум',
  max: 'Максимум',
  count: 'Количество',
  count_distinct: 'Различных',
  count_true: 'Число «Да»',
  count_empty: 'Пустых',
  count_false: 'Число «Нет»',
}
const numeric = new Set(['integer', 'decimal'])
const ordered = new Set(['integer', 'decimal', 'text', 'date', 'time', 'datetime'])

function allowedTotals(column: Column): TotalFunction[] {
  if (!column.filterable) return []
  return totalFunctions.filter((fn) => {
    if (fn === 'sum' || fn === 'avg') return numeric.has(column.type)
    if (fn === 'min' || fn === 'max') return ordered.has(column.type)
    if (fn === 'count_true' || fn === 'count_false') return column.type === 'boolean'
    if (fn === 'count_distinct') return column.type !== 'boolean'
    return true
  })
}

interface Props {
  column: Column
  totals: Total[]
  rules: TotalRule[]
  change: (rules: TotalRule[]) => void
  disabled?: boolean
}

export function TotalCell({ column, totals, rules, change, disabled }: Props) {
  const options = allowedTotals(column)
  if (!options.length) return null
  const selected = rules
    .map((rule, index) => ({ ...rule, index }))
    .filter((rule) => rule.column === column.uuid)
  const available = options.filter((fn) => !selected.some((rule) => rule.function === fn))
  return (
    <>
      {selected.map((rule, slot) => (
        <TotalPicker
          key={slot}
          column={column}
          selected={rule.function}
          total={totals.find(
            (item) => item.column === column.uuid && item.function === rule.function,
          )}
          options={options.filter((fn) => fn === rule.function || available.includes(fn))}
          disabled={disabled}
          change={(fn) => {
            if (!fn) change(rules.filter((_, index) => index !== rule.index))
            else
              change(
                rules.map((item, index) =>
                  index === rule.index ? { ...item, function: fn } : item,
                ),
              )
          }}
        />
      ))}
      {available.length > 0 && (
        <TotalPicker
          key={selected.length}
          column={column}
          options={available}
          disabled={disabled}
          atLimit={rules.length >= 10}
          additional={selected.length > 0}
          change={(fn) => {
            if (fn) change([...rules, { column: column.uuid, function: fn }])
          }}
        />
      )}
    </>
  )
}

interface PickerProps {
  column: Column
  options: TotalFunction[]
  change: (fn?: TotalFunction) => void
  selected?: TotalFunction
  total?: Total
  disabled?: boolean
  atLimit?: boolean
  additional?: boolean
}

function TotalPicker({
  column,
  options,
  change,
  selected,
  total,
  disabled,
  atLimit,
  additional,
}: PickerProps) {
  const label = selected ? labels[selected] : 'Не выбрано'
  const display = total?.issue
    ? (total.issue.kind === 'error' ? 'Ошибка. ' : 'Пусто. ') + total.issue.message
    : total &&
      formatCellValue(
        selected?.startsWith('count') ? 'integer' : selected === 'avg' ? 'decimal' : column.type,
        total.value,
      )
  return (
    <Menu.Root>
      <Menu.Trigger
        type="button"
        disabled={disabled || atLimit}
        aria-label={
          additional
            ? 'Добавить итог ' + column.title
            : 'Итог ' + column.title + ', ' + label + (display ? ', ' + display : '')
        }
        title={
          atLimit ? 'Можно выбрать до 10 итогов' : display || (additional ? 'Добавить итог' : label)
        }
        className={
          'flex w-full items-center gap-2 px-3 py-1 text-left text-sm hover:bg-accent disabled:opacity-55 ' +
          (additional ? 'min-h-8 text-xs text-muted-foreground' : 'min-h-11 justify-between')
        }
      >
        {additional ? (
          <>
            <Plus aria-hidden className="size-4 shrink-0" /> Добавить итог
          </>
        ) : (
          <>
            <span className="min-w-0">
              <span className="block truncate text-xs text-muted-foreground">{label}</span>
              {display && (
                <span
                  className={
                    'block truncate tabular-nums ' +
                    (total?.issue?.kind === 'error' ? 'text-destructive' : '')
                  }
                >
                  {display}
                </span>
              )}
            </span>
            <ChevronDown aria-hidden className="size-4 shrink-0 text-muted-foreground" />
          </>
        )}
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Content
          align="start"
          collisionPadding={8}
          sideOffset={4}
          className="z-30 max-h-[var(--radix-dropdown-menu-content-available-height)] min-w-40 overflow-y-auto rounded-xl border bg-card p-1 text-sm shadow-lg"
        >
          <Menu.RadioGroup
            value={selected ?? ''}
            onValueChange={(value) => change(options.find((option) => option === value))}
          >
            {(additional ? options : (['', ...options] as const)).map((fn) => (
              <Menu.RadioItem
                key={fn}
                value={fn}
                className="flex min-h-10 items-center justify-between gap-3 rounded-md px-3 outline-none data-highlighted:bg-muted"
              >
                {fn ? labels[fn] : 'Не выбрано'}
                <Menu.ItemIndicator>
                  <Check aria-hidden className="size-4" />
                </Menu.ItemIndicator>
              </Menu.RadioItem>
            ))}
          </Menu.RadioGroup>
        </Menu.Content>
      </Menu.Portal>
    </Menu.Root>
  )
}
