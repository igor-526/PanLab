import {
  keepPreviousData,
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import { useSessionActions } from '@/features/auth'
import type { TableQuerySpec } from '@/types/tableQuery'
import {
  execute,
  preview,
  previewFormula,
  readTable,
  type Command,
  type FormulaInput,
} from '../services/cosmetics'

const queryKey = ['cosmetics']
export function useCosmetics(spec: TableQuerySpec) {
  const { run } = useSessionActions()
  const client = useQueryClient()
  const query = useInfiniteQuery({
    queryKey: [...queryKey, spec],
    queryFn: ({ pageParam }) => run(() => readTable(spec, pageParam)),
    initialPageParam: 0,
    getNextPageParam: (last, pages) => {
      const loaded = pages.reduce((sum, page) => sum + page.rows.length, 0)
      return last.rows.length && loaded < last.total ? loaded : undefined
    },
    placeholderData: keepPreviousData,
    retry: false,
    refetchOnWindowFocus: false,
  })
  const pages = query.data?.pages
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
    scope: { id: 'cosmetics' },
    mutationFn: (command: Command) => run(() => execute(command)),
    onSuccess: () => client.invalidateQueries({ queryKey }),
  })
  return { query, data, change }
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
