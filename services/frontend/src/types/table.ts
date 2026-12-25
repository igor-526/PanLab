import { caseFold } from 'unicode-case-folding'
import { z } from 'zod'
import { filterOperator } from './tableQuery'

export const fieldType = z.enum([
  'text',
  'integer',
  'decimal',
  'boolean',
  'date',
  'time',
  'datetime',
  'dictionary',
])
export type FieldType = z.infer<typeof fieldType>
export const formulaType = fieldType.exclude(['dictionary'])
export const formulaLength = 32_768
const appearance = z.object({
  hint: z.string(),
  align: z.enum(['left', 'center', 'right']),
  bold: z.boolean(),
  italic: z.boolean(),
  underline: z.boolean(),
})
function trimOption(label: string) {
  // Python strip() включает четыре разделителя U+001C…U+001F и сохраняет BOM.
  // eslint-disable-next-line no-control-regex
  return label.replace(/^[\p{White_Space}\u001c-\u001f]+|[\p{White_Space}\u001c-\u001f]+$/gu, '')
}
const option = z.object({
  uuid: z.uuid(),
  label: z.string().transform(trimOption).pipe(z.string().min(1)),
})
export function validateOptions(labels: string[]) {
  // unicode-case-folding 1.1.1 использует Unicode 17, как Python на сервере.
  const normalized = labels.map((label) => caseFold(trimOption(label)))
  const counts = new Map<string, number>()
  for (const label of normalized) counts.set(label, (counts.get(label) ?? 0) + 1)
  return normalized.map((label) => {
    if (label.includes('\0')) return 'Название содержит недопустимый символ'
    if (!label) return 'Введите название варианта'
    if (label === 'не выбрано') return 'Название «Не выбрано» зарезервировано'
    if (counts.get(label)! > 1) return 'Названия вариантов должны различаться'
    return true
  })
}
export const settings = z.object({
  multiple: z.boolean().nullish(),
  options: z.array(option.partial({ uuid: true })).nullish(),
  title: z.string().trim().min(1),
  type: fieldType,
  editable: z.boolean(),
  header: appearance,
  cell: appearance,
  fill: z
    .string()
    .regex(/^#[\da-f]{6}$/i)
    .nullable(),
})
export type Settings = z.infer<typeof settings>
export const slug = z.string().regex(/^[a-z0-9_]+$/)
const baseColumn = settings.extend({
  uuid: z.uuid(),
  key: slug,
  pinned: z.boolean(),
  movable: z.boolean(),
  configurable: z.boolean(),
  filterable: z.boolean(),
  sortable: z.boolean(),
  operators: z.array(filterOperator),
  formula: z
    .object({
      expression: z
        .string()
        .min(1)
        .refine((value) => Array.from(value).length <= formulaLength),
      revision: z.int().positive(),
    })
    .nullable(),
})
const dictionary = baseColumn.extend({
  type: z.literal('dictionary'),
  formula: z.null(),
  multiple: z.boolean(),
  options: z.array(option).refine((items) => {
    const ids = new Set(items.map((item) => item.uuid))
    const labels = items.map((item) => item.label)
    return ids.size === items.length && validateOptions(labels).every((issue) => issue === true)
  }),
})
export type Dictionary = z.infer<typeof dictionary>
const column = z.discriminatedUnion('type', [
  dictionary,
  baseColumn.extend({
    type: formulaType,
    multiple: z.null().optional(),
    options: z.null().optional(),
  }),
])
export type Column = z.infer<typeof column>
const value = z.union([z.string(), z.number(), z.boolean(), z.array(z.uuid()).min(1), z.null()])
export type Value = z.infer<typeof value>
export const formulaIssue = z.object({
  kind: z.enum(['empty', 'error']),
  message: z.string().min(1),
})
export type FormulaIssue = z.infer<typeof formulaIssue>
const row = z.object({
  uuid: z.uuid(),
  values: z.record(slug, value),
  endpoints: z.record(slug, z.string()),
  formula_issues: z.record(slug, formulaIssue),
})
export type Row = z.infer<typeof row>
export const totalSchema = z.object({
  column: z.uuid(),
  function: z.string(),
  value: z.union([z.string(), z.number(), z.boolean()]).nullable(),
  issue: formulaIssue.nullable(),
})
export type Total = z.infer<typeof totalSchema>
export const table = z.object({
  columns: z.array(column).min(1),
  rows: z.array(row),
  total: z.int().nonnegative(),
  limit: z.int().min(1).max(100),
  offset: z.int().nonnegative(),
  totals: z.array(totalSchema).default([]),
})
export type TableData = z.infer<typeof table>
