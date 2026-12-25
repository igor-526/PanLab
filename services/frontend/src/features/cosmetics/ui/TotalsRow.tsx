import { useState } from 'react'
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
}
const numeric = new Set(['integer', 'decimal'])
const ordered = new Set(['integer', 'decimal', 'text', 'date', 'time', 'datetime'])

/** Функции итога, допустимые для типа колонки, как на сервере. */
export function allowedTotals(column: Column): TotalFunction[] {
  if (!column.filterable) return []
  return totalFunctions.filter((fn) => {
    if (fn === 'sum' || fn === 'avg') return numeric.has(column.type)
    if (fn === 'min' || fn === 'max') return ordered.has(column.type)
    if (fn === 'count_true') return column.type === 'boolean'
    if (fn === 'count_distinct') return column.type !== 'boolean'
    return true
  })
}

interface Props {
  columns: Column[]
  totals: Total[]
  rules: TotalRule[]
  change: (rules: TotalRule[]) => void
}

/** Итоги по всем строкам фильтра. Показываются только при активном фильтре, выбор живёт в состоянии страницы. */
export function TotalsRow({ columns, totals, rules, change }: Props) {
  const [open, setOpen] = useState(false)
  return (
    <section aria-label="Итоги по фильтру" className="grid gap-2 rounded-2xl border bg-card p-3">
      <div className="flex items-center gap-2">
        <h2 className="mr-auto text-base">Итоги по фильтру</h2>
        <button
          type="button"
          className="min-h-11 rounded-lg px-3 underline underline-offset-4"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open ? 'Скрыть выбор' : 'Выбрать итоги'}
        </button>
      </div>
      {open && (
        <div className="grid gap-2 sm:grid-cols-2">
          {columns.map((column) => {
            const options = allowedTotals(column)
            if (!options.length) return null
            const rule = rules.find((item) => item.column === column.uuid)
            return (
              <label key={column.uuid} className="grid gap-1 text-sm">
                {column.title}
                <select
                  className="min-h-11 rounded-lg border border-input bg-card px-2"
                  value={rule?.function ?? ''}
                  onChange={(event) => {
                    const rest = rules.filter((item) => item.column !== column.uuid)
                    const value = event.target.value as TotalFunction | ''
                    change(value ? [...rest, { column: column.uuid, function: value }] : rest)
                  }}
                >
                  <option value="">Без итога</option>
                  {options.map((fn) => (
                    <option key={fn} value={fn}>
                      {labels[fn]}
                    </option>
                  ))}
                </select>
              </label>
            )
          })}
        </div>
      )}
      {totals.length > 0 && (
        <ul className="grid gap-1 text-sm">
          {totals.map((total) => {
            const column = columns.find((item) => item.uuid === total.column)
            const fn = total.function as TotalFunction
            const count = fn.startsWith('count')
            return (
              <li key={total.column + total.function} className="flex flex-wrap gap-2">
                <span className="font-semibold">
                  {column?.title}: {labels[fn] ?? total.function}
                </span>
                <span className={total.issue?.kind === 'error' ? 'text-destructive' : ''}>
                  {total.issue
                    ? (total.issue.kind === 'error' ? 'Ошибка. ' : 'Пусто. ') + total.issue.message
                    : formatCellValue(
                        count || column?.type === 'integer'
                          ? 'integer'
                          : (column?.type ?? 'decimal'),
                        total.value,
                      )}
                </span>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
