import { useState } from 'react'
import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useSessionActions } from '@/features/auth'
import type { TableQuerySpec } from '@/types/tableQuery'
import {
  execute,
  isWorkspaceUnavailable,
  preview,
  previewFormula,
  readTable,
  type Command,
  type FormulaInput,
} from '../services/cosmetics'

export const cosmeticsKey = (workspace?: string) => ['cosmetics', workspace]

export function useCosmetics(spec: TableQuerySpec, workspace?: string) {
  const queryKey = cosmeticsKey(workspace)
  const { run } = useSessionActions()
  const client = useQueryClient()
  const query = useInfiniteQuery({
    queryKey: [...queryKey, spec],
    queryFn: ({ pageParam }) => run(() => readTable(spec, pageParam, workspace)),
    initialPageParam: 0,
    getNextPageParam: (last, pages) => {
      const loaded = pages.reduce((sum, page) => sum + page.rows.length, 0)
      return last.rows.length && loaded < last.total ? loaded : undefined
    },
    retry: false,
    refetchOnWindowFocus: false,
  })
  // Смена ключа запроса и ошибка оставляют последнюю выдачу только текущего пространства.
  const [last, setLast] = useState({ workspace, data: query.data })
  if (last.workspace !== workspace || (query.data && query.data !== last.data))
    setLast({ workspace, data: query.data })
  const pages = (query.data ?? (last.workspace === workspace ? last.data : undefined))?.pages
  const first = pages?.at(-1)
  // Колонки и общее число берутся из последней страницы, строки склеиваются без повторов.
  const seen = new Set<string>()
  const data = pages &&
    first && {
      ...first,
      rows: pages.flatMap((page) =>
        page.rows.filter((row) => !seen.has(row.uuid) && !!seen.add(row.uuid)),
      ),
    }
  const change = useMutation({
    mutationKey: queryKey,
    scope: { id: 'cosmetics:' + workspace },
    mutationFn: (command: Command) => run(() => execute(command, workspace)),
    onSuccess: () => client.invalidateQueries({ queryKey }),
  })
  const unavailable = [query.error, change.error].some(isWorkspaceUnavailable)
  return { query, data, change, unavailable }
}

export function usePreview(name: string, uuid?: string, workspace?: string) {
  const { run } = useSessionActions()
  return useQuery({
    queryKey: ['slug', workspace, name, uuid],
    enabled: !!name.trim(),
    retry: false,
    gcTime: 0,
    queryFn: () => run(() => preview(name, uuid, workspace)),
  })
}

export function useFormulaPreview(workspace?: string) {
  const { run } = useSessionActions()
  return useMutation({
    mutationFn: (input: FormulaInput) => run(() => previewFormula(input, workspace)),
  })
}
