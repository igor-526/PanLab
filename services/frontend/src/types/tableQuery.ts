import { z } from 'zod'

export const filterOperator = z.enum([
  'equals',
  'contains',
  'regex',
  'gt',
  'gte',
  'lt',
  'lte',
  'is',
  'in',
  'not_in',
])
export type FilterOperator = z.infer<typeof filterOperator>
export type Logic = 'and' | 'or'
export type SortDirection = 'asc' | 'desc'
export type FilterValue = string | number | boolean | string[]
export interface FilterCondition {
  logic: Logic | null
  column: string
  operator: FilterOperator
  value: FilterValue
}
export interface FilterGroup {
  logic: Logic | null
  conditions: FilterCondition[]
}
export interface SortRule {
  column: string
  direction: SortDirection
}
export const totalFunctions = [
  'sum',
  'avg',
  'min',
  'max',
  'count',
  'count_distinct',
  'count_true',
  'count_empty',
  'count_false',
] as const
export type TotalFunction = (typeof totalFunctions)[number]
export interface TotalRule {
  column: string
  function: TotalFunction
}
export interface TableQuerySpec {
  preset_id?: string
  column_uuids?: string[]
  search?: string
  filter: { groups: FilterGroup[] }
  sort: SortRule[]
  totals?: TotalRule[]
}
export const emptySpec: TableQuerySpec = { filter: { groups: [] }, sort: [] }
/** Размер страницы совпадает со значением по умолчанию на сервере. */
export const pageSize = 50
export const maxSortRules = 5

/** Черновики хранят значения полей как строки, пока пользователь вводит условие. */
export interface ConditionDraft {
  id: string
  logic: Logic | ''
  column: string
  operator: FilterOperator | ''
  value: string | string[]
  savedValue?: FilterValue
}
export interface GroupDraft {
  id: string
  logic: Logic | ''
  conditions: ConditionDraft[]
}
export interface SortDraft {
  id: string
  column: string
  direction: SortDirection
}
