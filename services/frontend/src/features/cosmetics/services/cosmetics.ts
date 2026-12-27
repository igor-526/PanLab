import { z } from 'zod'
import { ApiError, request } from '@/api/client'
import type { TableQuerySpec } from '@/types/tableQuery'
import { pageSize } from '@/types/tableQuery'
import {
  table,
  slug,
  formulaIssue,
  type formulaType,
  type Settings,
  type Value,
} from '@/types/table'

const path = '/cosmetics'
export const nameColumnUuid = '00000000-0000-0000-0000-000000000000'

export function isWorkspaceUnavailable(error: unknown): boolean {
  return error instanceof ApiError && error.message === 'Воркспейс недоступен'
}

export function isColumnSelectionUnavailable(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    error.status === 400 &&
    error.message === 'Колонка для отображения не найдена. Обновите таблицу'
  )
}

export function inWorkspace(endpoint: string, workspace?: string): string {
  if (!workspace) return endpoint
  return (
    endpoint +
    (endpoint.includes('?') ? '&' : '?') +
    new URLSearchParams({ workspace_uuid: workspace })
  )
}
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
  .extend({
    formula_context: z.string().min(1),
    visible_column_uuids: z.array(z.uuid()).optional(),
  })
  .refine(({ columns, rows, visible_column_uuids }) => {
    const first = columns[0]
    if (
      first?.uuid !== nameColumnUuid ||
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
    const selected = new Set(visible_column_uuids)
    const visible = visible_column_uuids ? columns.filter((c) => selected.has(c.uuid)) : columns
    if (
      visible_column_uuids &&
      (visible_column_uuids[0] !== first.uuid ||
        selected.size !== visible_column_uuids.length ||
        visible.length !== selected.size)
    )
      return false
    const keys = new Set(visible.map((c) => c.key))
    const formulaKeys = new Set(visible.filter((c) => c.formula).map((c) => c.key))
    if (
      rows.some(
        (row) =>
          (visible_column_uuids &&
            (Object.keys(row.values).some((key) => !keys.has(key)) ||
              Object.keys(row.endpoints).some((key) => !keys.has(key)))) ||
          Object.keys(row.formula_issues).some((key) => !formulaKeys.has(key)),
      )
    )
      return false
    if (columns.some((c) => c.formula && c.editable)) return false
    return visible.every((c) => {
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
/** Без выбора колонок, поиска, фильтра, сортировки и итогов используется GET. */
export function readTable(
  spec?: TableQuerySpec,
  offset = 0,
  workspace?: string,
  signal?: AbortSignal,
) {
  const pagination = { limit: pageSize, offset }
  if (spec?.preset_id)
    return request(
      inWorkspace(path + '/query', workspace),
      cosmetics,
      {
        preset_id: spec.preset_id,
        pagination,
      },
      'POST',
      signal,
    )
  if (
    spec &&
    (spec.column_uuids ||
      spec.search ||
      spec.filter.groups.length ||
      spec.sort.length ||
      spec.totals?.length)
  )
    return request(
      inWorkspace(path + '/query', workspace),
      cosmetics,
      {
        ...spec,
        pagination,
      },
      'POST',
      signal,
    )
  return request(
    inWorkspace(
      path + '?' + new URLSearchParams({ limit: String(pageSize), offset: String(offset) }),
      workspace,
    ),
    cosmetics,
    undefined,
    'GET',
    signal,
  )
}
type FormulaWrite = { expression: string; context: string; revision?: number }
export type FormulaInput = FormulaWrite & { type: z.infer<typeof formulaType>; column?: string }
export function previewFormula(input: FormulaInput, workspace?: string) {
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
    inWorkspace(path + '/columns/formula-preview', workspace),
    z.object({
      rows: z.array(row).max(5),
      aggregates: z.array(aggregate).default([]),
      dependencies: z.array(dependency).default([]),
      warnings: z.array(z.string()).default([]),
    }),
    input,
  )
}
export function preview(name: string, uuid?: string, workspace?: string) {
  const query = new URLSearchParams({ name })
  if (uuid) query.set('uuid', uuid)
  return request(
    inWorkspace(path + '/columns/preview?' + query, workspace),
    z.object({ key: slug }),
  )
}
export type Command =
  | { action: 'add'; name: string }
  | { action: 'column'; settings: Settings & { formula?: FormulaWrite }; uuid?: string }
  | { action: 'delete'; target: 'rows' | 'columns'; uuid: string }
  | { action: 'order'; uuids: string[] }
  | { action: 'pin'; uuid: string; pinned: boolean }
  | { action: 'save'; endpoint: string; key: string; value: Value }
export function execute(command: Command, workspace?: string) {
  const send = (endpoint: string, body?: object, method?: 'DELETE') =>
    request(inWorkspace(endpoint, workspace), z.undefined(), body, method)
  switch (command.action) {
    case 'add':
      return send(path + '/rows', { name: command.name })
    case 'column':
      return send(path + '/columns' + (command.uuid ? '/' + command.uuid : ''), command.settings)
    case 'delete':
      return send(path + '/' + command.target + '/' + command.uuid, undefined, 'DELETE')
    case 'order':
      return send(path + '/columns/order', { uuids: command.uuids })
    case 'pin':
      return send(path + '/columns/' + command.uuid + '/pin', { pinned: command.pinned })
    case 'save':
      return send(command.endpoint.slice(endpointRoot.length), {
        [command.key]: command.value,
      })
  }
}
