import { z } from 'zod'
import { request } from '@/api/client'
import { apiRoot } from '@/config/api'
import { table, slug, type Settings, type Value } from '@/types/table'

const path = '/cosmetics'
const types = {
  text: z.string(),
  decimal: z.number(),
  integer: z.int(),
  boolean: z.boolean(),
  date: z.iso.date(),
  datetime: z.iso.datetime(),
  time: z.iso.time({ precision: -1 }),
}
const cosmetics = table.refine(({ columns, rows }) => {
  const first = columns[0]
  if (
    first?.uuid !== '00000000-0000-0000-0000-000000000000' ||
    first.key !== 'name' ||
    first.type !== 'text' ||
    !first.pinned ||
    first.configurable ||
    first.movable ||
    !first.editable
  )
    return false
  if (
    new Set(columns.map((c) => c.key)).size !== columns.length ||
    new Set(columns.map((c) => c.uuid)).size !== columns.length
  )
    return false
  return columns.every((c) => {
    const positions = new Map(c.options?.map(({ uuid }, index) => [uuid, index]))
    return rows.every((row) => {
      const value = row.values[c.key]
      const url = apiRoot + path + '/rows/' + row.uuid + (c === first ? '' : '/cells/' + c.uuid)
      if (c.editable ? row.endpoints[c.key] !== url : Object.hasOwn(row.endpoints, c.key))
        return false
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
export function readTable() {
  return request(path, cosmetics)
}
export function preview(name: string, uuid?: string) {
  const query = new URLSearchParams({ name })
  if (uuid) query.set('uuid', uuid)
  return request(path + '/columns/preview?' + query, z.object({ key: slug }))
}
export type Command =
  | { action: 'add'; name: string }
  | { action: 'column'; settings: Settings; uuid?: string }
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
      return request(command.endpoint.slice(apiRoot.length), empty, {
        [command.key]: command.value,
      })
  }
}
