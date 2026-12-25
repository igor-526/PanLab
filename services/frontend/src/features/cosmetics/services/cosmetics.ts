import { z } from 'zod'
import { request } from '@/api/client'
import type { TableQuerySpec } from '@/types/tableQuery'
import { pageSize } from '@/types/tableQuery'
import {
  table,
  slug,
  formulaIssue,
  totalSchema,
  type formulaType,
  type Settings,
  type Value,
} from '@/types/table'

const path = '/cosmetics'
/** Backend отдаёт endpoints относительно своего корня, не зависящего от VITE_API_BASE_URL. */
const endpointRoot = '/api'
const types = {
  text: z.string(),
  decimal: z.number(),
  integer: z.int(),
  boolean: z.boolean(),
  date: z.iso.date(),
  datetime: z.iso.datetime(),
  time: z.iso.time({ precision: -1 }),
}
const cosmetics = table
  .extend({ formula_context: z.string().min(1), totals: z.array(totalSchema).default([]) })
  .refine(({ columns, rows }) => {
    const first = columns[0]
    if (
      first?.uuid !== '00000000-0000-0000-0000-000000000000' ||
      first.key !== 'name' ||
      first.type !== 'text' ||
      !first.pinned ||
      first.configurable ||
      first.movable ||
      !first.editable ||
      first.formula
    )
      return false
    if (
      new Set(columns.map((c) => c.key)).size !== columns.length ||
      new Set(columns.map((c) => c.uuid)).size !== columns.length
    )
      return false
    const formulaKeys = new Set(columns.filter((c) => c.formula).map((c) => c.key))
    if (rows.some((row) => Object.keys(row.formula_issues).some((key) => !formulaKeys.has(key))))
      return false
    return columns.every((c) => {
      if (c.formula && c.editable) return false
      const positions = new Map(c.options?.map(({ uuid }, index) => [uuid, index]))
      return rows.every((row) => {
        const value = row.values[c.key]
        const url =
          endpointRoot + path + '/rows/' + row.uuid + (c === first ? '' : '/cells/' + c.uuid)
        if (c.editable ? row.endpoints[c.key] !== url : Object.hasOwn(row.endpoints, c.key))
          return false
        if (row.formula_issues[c.key] && value !== null) return false
        if (value === null) return c !== first
        if (c.type !== 'dictionary') return types[c.type].safeParse(value).success
        if (!Array.isArray(value) || (!c.multiple && value.length > 1)) return false
        let previous = -1
        for (const id of value) {
          const position = positions.get(id)
          if (position === undefined || position <= previous) return false
          previous = position
        }
        return true
      })
    })
  })
export type CosmeticsTable = z.infer<typeof cosmetics>
/** Без фильтра и сортировки используется простой GET, иначе универсальный запрос. */
export function readTable(spec?: TableQuerySpec, offset = 0) {
  if (spec && (spec.filter.groups.length || spec.sort.length || spec.totals?.length))
    return request(path + '/query', cosmetics, {
      ...spec,
      pagination: { limit: pageSize, offset },
    })
  return request(
    path + '?' + new URLSearchParams({ limit: String(pageSize), offset: String(offset) }),
    cosmetics,
  )
}
type FormulaWrite = { expression: string; context: string; revision?: number }
export type FormulaInput = FormulaWrite & { type: z.infer<typeof formulaType>; column?: string }
export function previewFormula(input: FormulaInput) {
  const row = z
    .object({
      uuid: z.uuid(),
      name: z.string(),
      value: types[input.type].nullable(),
      issue: formulaIssue.nullable(),
    })
    .refine(({ value, issue }) => issue === null || value === null)
  const aggregate = z.object({
    expression: z.string(),
    value: z.union([z.string(), z.number(), z.boolean()]).nullable(),
    issue: formulaIssue.nullable(),
  })
  const dependency = z.object({ uuid: z.uuid(), title: z.string(), formula: z.boolean() })
  return request(
    path + '/columns/formula-preview',
    z.object({
      rows: z.array(row).max(5),
      aggregates: z.array(aggregate).default([]),
      dependencies: z.array(dependency).default([]),
      warnings: z.array(z.string()).default([]),
    }),
    input,
  )
}
export function preview(name: string, uuid?: string) {
  const query = new URLSearchParams({ name })
  if (uuid) query.set('uuid', uuid)
  return request(path + '/columns/preview?' + query, z.object({ key: slug }))
}
export type Command =
  | { action: 'add'; name: string }
  | { action: 'column'; settings: Settings & { formula?: FormulaWrite }; uuid?: string }
  | { action: 'delete'; target: 'rows' | 'columns'; uuid: string }
  | { action: 'order'; uuids: string[] }
  | { action: 'pin'; uuid: string; pinned: boolean }
  | { action: 'save'; endpoint: string; key: string; value: Value }
export function execute(command: Command) {
  const empty = z.undefined()
  switch (command.action) {
    case 'add':
      return request(path + '/rows', empty, { name: command.name })
    case 'column':
      return request(
        path + '/columns' + (command.uuid ? '/' + command.uuid : ''),
        empty,
        command.settings,
      )
    case 'delete':
      return request(path + '/' + command.target + '/' + command.uuid, empty, undefined, 'DELETE')
    case 'order':
      return request(path + '/columns/order', empty, { uuids: command.uuids })
    case 'pin':
      return request(path + '/columns/' + command.uuid + '/pin', empty, { pinned: command.pinned })
    case 'save':
      return request(command.endpoint.slice(endpointRoot.length), empty, {
        [command.key]: command.value,
      })
  }
}
