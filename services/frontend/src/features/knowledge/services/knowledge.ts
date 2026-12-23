import { z } from 'zod'
import { request } from '@/api/client'

const item = z.object({
  uuid: z.uuid(),
  name: z.string().min(1).max(255),
  parent_uuid: z.uuid().nullable(),
})
const article = item.extend({ markdown: z.string() })
export type Item = z.infer<typeof item>
export type Resource = 'articles' | 'folders'
export type Command =
  | { action: 'create'; resource: Resource; name: string; parent_uuid: string | null }
  | { action: 'rename'; resource: Resource; uuid: string; name: string }
  | { action: 'delete'; resource: Resource; uuids: string[] }
  | { action: 'move'; resource: Resource; uuids: string[]; target_folder_uuid: string | null }

export const list = (resource: Resource) => request('/knowledge/' + resource, item.array())
export const readArticle = (uuid: string) => request('/knowledge/articles/' + uuid, article)
export const saveArticle = (uuid: string, markdown: string) =>
  request('/knowledge/articles/' + uuid, z.undefined(), { markdown })

export async function updateTree(command: Command) {
  const path = '/knowledge/' + command.resource
  switch (command.action) {
    case 'create':
      return request(path, item, { name: command.name, parent_uuid: command.parent_uuid })
    case 'rename':
      return request(path + '/' + command.uuid + '/rename', z.undefined(), { name: command.name })
    case 'move':
      return request(path + '/move', z.undefined(), {
        uuids: command.uuids,
        target_folder_uuid: command.target_folder_uuid,
      })
    case 'delete':
      return request(path + '/delete', z.undefined(), { uuids: command.uuids })
  }
}
