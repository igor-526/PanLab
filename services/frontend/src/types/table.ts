import { z } from 'zod'

export const fieldType = z.enum([
  'text',
  'integer',
  'decimal',
  'boolean',
  'date',
  'time',
  'datetime',
])
export type FieldType = z.infer<typeof fieldType>
const appearance = z.object({
  hint: z.string(),
  align: z.enum(['left', 'center', 'right']),
  bold: z.boolean(),
  italic: z.boolean(),
  underline: z.boolean(),
})
export const settings = z.object({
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
const column = settings.extend({
  uuid: z.uuid(),
  key: slug,
  pinned: z.boolean(),
  movable: z.boolean(),
  configurable: z.boolean(),
  filterable: z.boolean(),
  sortable: z.boolean(),
})
export type Column = z.infer<typeof column>
const value = z.union([z.string(), z.number(), z.boolean(), z.null()])
export type Value = z.infer<typeof value>
const row = z.object({
  uuid: z.uuid(),
  values: z.record(slug, value),
  endpoints: z.record(slug, z.string()),
})
export type Row = z.infer<typeof row>
export const table = z.object({ columns: z.array(column).min(1), rows: z.array(row) })
export type TableData = z.infer<typeof table>
