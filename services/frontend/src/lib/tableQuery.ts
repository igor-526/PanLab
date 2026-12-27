import type { Column } from '@/types/table'
import type {
  ConditionDraft,
  FilterCondition,
  FilterGroup,
  FilterOperator,
  FilterValue,
  GroupDraft,
  SortDraft,
  SortRule,
} from '@/types/tableQuery'
import { toLocal, toUTC } from './dateTime'

export type Built<T> = { ok: true; value: T } | { ok: false; error: string }
const fail = (error: string): Built<never> => ({ ok: false, error })
export const logicLabels = { and: 'И', or: 'ИЛИ' } as const
export const directionLabels = { asc: 'Прямая', desc: 'Обратная' } as const
const comparison = {
  gt: 'больше',
  gte: 'больше или равно',
  lt: 'меньше',
  lte: 'меньше или равно',
  equals: 'равно',
}
export function operatorLabel(column: Column, operator: FilterOperator) {
  if (column.type === 'text' && operator === 'equals') return 'полное совпадение'
  const labels: Record<FilterOperator, string> = {
    contains: 'вхождение',
    regex: 'регулярное выражение',
    is: 'значение',
    in: 'один из',
    not_in: 'не один из',
    ...comparison,
  }
  return labels[operator]
}
export function newId() {
  return crypto.randomUUID()
}
export const newCondition = (): ConditionDraft => ({
  id: newId(),
  logic: '',
  column: '',
  operator: '',
  value: '',
})
export const newGroup = (): GroupDraft => ({ id: newId(), logic: '', conditions: [] })

export function filterDraftFrom(groups: FilterGroup[], columns: Column[]): GroupDraft[] {
  if (!groups.length) return [newGroup()]
  const types = new Map(columns.map((column) => [column.uuid, column.type]))
  return groups.map((group) => ({
    id: newId(),
    logic: group.logic ?? '',
    conditions: group.conditions.map((item) => {
      const type = types.get(item.column)
      return {
        id: newId(),
        logic: item.logic ?? '',
        column: item.column,
        operator: item.operator,
        value: Array.isArray(item.value)
          ? item.value
          : type === 'time' || type === 'datetime'
            ? toLocal(type, String(item.value))
            : String(item.value),
        savedValue: item.value,
      }
    }),
  }))
}

function convert(column: Column, raw: string | string[]): Built<FilterValue> {
  const bad = fail('Проверьте значение для колонки «' + column.title + '»')
  if (column.type === 'dictionary')
    return Array.isArray(raw) && raw.length ? { ok: true, value: raw } : bad
  if (Array.isArray(raw) || !raw.trim()) return bad
  const ok = (value: FilterValue): Built<FilterValue> => ({ ok: true, value })
  switch (column.type) {
    case 'text':
      return ok(raw)
    case 'integer': {
      const number = Number(raw)
      return /^-?\d+$/.test(raw.trim()) && Number.isSafeInteger(number) ? ok(number) : bad
    }
    case 'decimal': {
      const number = Number(raw.trim().replace(',', '.'))
      return Number.isFinite(number) ? ok(number) : bad
    }
    case 'boolean':
      return raw === 'true' || raw === 'false' ? ok(raw === 'true') : bad
    case 'date':
      return ok(raw)
    default:
      try {
        return ok(toUTC(column.type, raw))
      } catch {
        return bad
      }
  }
}

/** Собирает запрос из черновика, пустые группы пропускаются, неполные условия считаются ошибкой. */
export function buildFilter(groups: GroupDraft[], columns: Column[]): Built<FilterGroup[]> {
  const result: FilterGroup[] = []
  for (const group of groups) {
    if (!group.conditions.length) continue
    if (result.length && !group.logic) return fail('Выберите логику между группами')
    const conditions: FilterCondition[] = []
    for (const item of group.conditions) {
      const column = columns.find((c) => c.uuid === item.column)
      if (conditions.length && !item.logic) return fail('Выберите логику условия')
      if (!column || !item.operator || !column.operators.includes(item.operator))
        return fail('Заполните колонку и действие условия')
      const value =
        item.savedValue === undefined
          ? convert(column, item.value)
          : { ok: true as const, value: item.savedValue }
      if (!value.ok) return value
      conditions.push({
        logic: conditions.length ? (item.logic as 'and' | 'or') : null,
        column: item.column,
        operator: item.operator,
        value: value.value,
      })
    }
    result.push({ logic: result.length ? (group.logic as 'and' | 'or') : null, conditions })
  }
  return { ok: true, value: result }
}

export function buildSort(rules: SortDraft[], columns: Column[]): Built<SortRule[]> {
  const used = new Set<string>()
  for (const rule of rules) {
    if (!columns.some((c) => c.uuid === rule.column)) return fail('Выберите колонку сортировки')
    if (used.has(rule.column)) return fail('Колонка не может повторяться')
    used.add(rule.column)
  }
  return { ok: true, value: rules.map(({ column, direction }) => ({ column, direction })) }
}
