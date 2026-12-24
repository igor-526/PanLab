import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useSessionActions } from '@/features/auth'
import {
  execute,
  preview,
  previewFormula,
  readTable,
  type Command,
  type FormulaInput,
} from '../services/cosmetics'

const queryKey = ['cosmetics']
export function useCosmetics() {
  const { run } = useSessionActions()
  const client = useQueryClient()
  const query = useQuery({
    queryKey,
    queryFn: () => run(readTable),
    retry: false,
    refetchOnWindowFocus: false,
  })
  const change = useMutation({
    scope: { id: 'cosmetics' },
    mutationFn: (command: Command) => run(() => execute(command)),
    onSuccess: () => client.invalidateQueries({ queryKey }),
  })
  return { query, change }
}

export function usePreview(name: string, uuid?: string) {
  const { run } = useSessionActions()
  return useQuery({
    queryKey: ['slug', name, uuid],
    enabled: !!name.trim(),
    retry: false,
    gcTime: 0,
    queryFn: () => run(() => preview(name, uuid)),
  })
}

export function useFormulaPreview() {
  const { run } = useSessionActions()
  return useMutation({ mutationFn: (input: FormulaInput) => run(() => previewFormula(input)) })
}
