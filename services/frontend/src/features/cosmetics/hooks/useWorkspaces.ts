import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useSessionActions } from '@/features/auth'
import { changeWorkspace, readWorkspaces, type WorkspaceCommand } from '../services/workspaces'
import { cosmeticsKey } from './useCosmetics'

export const workspacesKey = ['workspaces']

export function useWorkspaces() {
  const { run } = useSessionActions()
  const client = useQueryClient()
  const query = useQuery({
    queryKey: workspacesKey,
    queryFn: () => run(readWorkspaces),
    retry: false,
  })
  const change = useMutation({
    mutationFn: (cmd: WorkspaceCommand) => run(() => changeWorkspace(cmd)),
    onSuccess: async (_, cmd) => {
      if (cmd.action === 'delete') {
        client.removeQueries({ queryKey: cosmeticsKey(cmd.uuid), type: 'inactive' })
      }
      await Promise.all([
        query.refetch(),
        cmd.action === 'primary' || cmd.action === 'delete'
          ? client.invalidateQueries({ queryKey: ['session'] })
          : undefined,
      ])
    },
  })
  return { query, change }
}
