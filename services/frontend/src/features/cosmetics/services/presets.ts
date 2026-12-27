import { z } from 'zod'
import { ApiError, request } from '@/api/client'
import { filterOperator, totalFunctions } from '@/types/tableQuery'
import { inWorkspace } from './cosmetics'

const path = '/cosmetics/presets'
const summary = z.object({ uuid: z.uuid(), name: z.string().min(1) })
const logic = z.enum(['and', 'or']).nullable()
const condition = z.object({
  logic,
  column: z.uuid(),
  operator: filterOperator,
  value: z.union([z.string(), z.number(), z.boolean(), z.array(z.uuid())]),
})
const snapshot = z.object({
  filter: z.object({ groups: z.array(z.object({ logic, conditions: z.array(condition) })) }),
  sort: z.array(z.object({ column: z.uuid(), direction: z.enum(['asc', 'desc']) })),
  column_uuids: z
    .array(z.uuid())
    .nullish()
    .transform((value) => value ?? undefined),
  totals: z.array(z.object({ column: z.uuid(), function: z.enum(totalFunctions) })),
})
const preset = summary.extend(snapshot.shape)

export type PresetSummary = z.infer<typeof summary>
export type PresetSnapshot = z.input<typeof snapshot>
type Name = { name: string }
export type PresetCommand =
  | { action: 'create'; name: string; snapshot: PresetSnapshot }
  | { action: 'rename'; uuid: string; name: string }
  | { action: 'delete'; uuid: string }

export function listPresets(workspace?: string, signal?: AbortSignal) {
  return request(inWorkspace(path, workspace), z.array(summary), undefined, 'GET', signal)
}

export function readPreset(uuid: string, workspace?: string, signal?: AbortSignal) {
  return request(inWorkspace(path + '/' + uuid, workspace), preset, undefined, 'GET', signal)
}

export function isPresetUnavailable(error: Error) {
  return error instanceof ApiError && error.status === 404
}

export async function editPreset(command: PresetCommand, workspace?: string) {
  if (command.action === 'create') {
    await request(inWorkspace(path, workspace), summary.pick({ uuid: true }), {
      ...command.snapshot,
      name: command.name,
    })
    return
  }
  const endpoint = inWorkspace(path + '/' + command.uuid, workspace)
  if (command.action === 'rename') {
    const body: Name = { name: command.name }
    await request(endpoint, z.undefined(), body)
  } else await request(endpoint, z.undefined(), undefined, 'DELETE')
}
