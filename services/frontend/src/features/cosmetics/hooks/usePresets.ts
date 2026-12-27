import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useSessionActions } from '@/features/auth'
import {
  editPreset,
  isPresetUnavailable,
  listPresets,
  readPreset,
  type PresetCommand,
} from '../services/presets'
import { cosmeticsKey } from './useCosmetics'

export function usePresets(open: boolean, workspace?: string) {
  const { run } = useSessionActions()
  const client = useQueryClient()
  const key = [...cosmeticsKey(workspace), 'presets']
  const refresh = () => void client.invalidateQueries({ queryKey: key, exact: true })
  const refreshIfMissing = (error: Error) => {
    if (isPresetUnavailable(error)) refresh()
  }
  const list = useQuery({
    queryKey: key,
    enabled: open,
    queryFn: ({ signal }) => run(() => listPresets(workspace, signal)),
    retry: false,
  })
  const select = useMutation({
    mutationFn: (uuid: string) =>
      client.fetchQuery({
        queryKey: [...key, uuid],
        queryFn: ({ signal }) => run(() => readPreset(uuid, workspace, signal)),
        gcTime: 0,
        retry: false,
      }),
    onError: refreshIfMissing,
  })
  const edit = useMutation({
    mutationKey: key,
    mutationFn: (command: PresetCommand) => run(() => editPreset(command, workspace)),
    onSuccess: refresh,
    onError: refreshIfMissing,
  })
  return { list, select, edit }
}
