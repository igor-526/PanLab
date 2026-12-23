import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useSessionActions } from '@/features/auth'
import {
  list,
  readArticle,
  saveArticle,
  updateTree,
  type Command,
  type Resource,
} from '../services/knowledge'

const articleKey = (uuid: string) => ['knowledge', 'article', uuid]
function useList(resource: Resource) {
  const { run } = useSessionActions()
  return useQuery({
    queryKey: ['knowledge', resource],
    queryFn: () => run(() => list(resource)),
    retry: false,
  })
}

export function useTree(afterUpdate: (command: Command, created?: string) => void) {
  const { run } = useSessionActions()
  const client = useQueryClient()
  const folders = useList('folders')
  const articles = useList('articles')
  const mutation = useMutation({
    mutationFn: (command: Command) => run(() => updateTree(command)),
    onSuccess: async (created, command) => {
      if (command.resource === 'articles' && command.action === 'delete') {
        for (const uuid of command.uuids) client.removeQueries({ queryKey: articleKey(uuid) })
      }
      await client.invalidateQueries({ queryKey: ['knowledge', command.resource] })
      afterUpdate(command, created?.uuid)
    },
  })
  return { folders, articles, mutation }
}

export function useArticle(uuid: string, editing: boolean, onSaved: () => void) {
  const { run } = useSessionActions()
  const client = useQueryClient()
  const queryKey = articleKey(uuid)
  const query = useQuery({
    queryKey,
    queryFn: () => run(() => readArticle(uuid)),
    retry: false,
    enabled: !editing,
  })
  const save = useMutation({
    mutationFn: (markdown: string) => run(() => saveArticle(uuid, markdown)),
    onSuccess: (_, markdown) => {
      if (query.data) client.setQueryData(queryKey, { ...query.data, markdown })
      onSaved()
    },
  })
  return { query, save }
}
