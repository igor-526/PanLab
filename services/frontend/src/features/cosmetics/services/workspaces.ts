import { z } from 'zod'
import { request } from '@/api/client'

const path = '/workspaces'
const workspace = z.object({ uuid: z.uuid(), name: z.string().min(1), is_primary: z.boolean() })
const list = z
  .object({ workspaces: z.array(workspace).min(1) })
  .refine(
    ({ workspaces }) =>
      workspaces.filter(({ is_primary }) => is_primary).length === 1 &&
      new Set(workspaces.map(({ uuid }) => uuid)).size === workspaces.length,
  )
export type Workspace = z.infer<typeof workspace>

export function readWorkspaces() {
  return request(path, list)
}

export type WorkspaceCommand =
  | { action: 'create'; name: string }
  | { action: 'rename'; uuid: string; name: string }
  | { action: 'primary'; uuid: string }
  | { action: 'delete'; uuid: string; replacement?: string }

export async function changeWorkspace(cmd: WorkspaceCommand) {
  switch (cmd.action) {
    case 'create':
      return request(path, workspace, { name: cmd.name })
    case 'rename':
      return request(path + '/' + cmd.uuid, workspace, { name: cmd.name })
    case 'primary':
      await request(path + '/' + cmd.uuid + '/primary', z.undefined(), undefined, 'POST')
      break
    case 'delete': {
      const query = cmd.replacement
        ? '?' + new URLSearchParams({ replacement_uuid: cmd.replacement })
        : ''
      await request(path + '/' + cmd.uuid + query, z.undefined(), undefined, 'DELETE')
      break
    }
  }
}
