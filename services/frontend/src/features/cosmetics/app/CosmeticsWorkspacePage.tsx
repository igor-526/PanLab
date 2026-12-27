import { useCallback, useContext, useEffect, useState } from 'react'
import { useBlocker } from '@tanstack/react-router'
import { useIsMutating, useQueryClient } from '@tanstack/react-query'
import { LoaderCircle } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { cosmeticsKey } from '../hooks/useCosmetics'
import { useWorkspaces } from '../hooks/useWorkspaces'
import { CosmeticsPage } from './CosmeticsPage'
import { ColumnSelections } from './columnSelections'

interface Props {
  workspace?: string
  selectWorkspace: (uuid: string, replace?: boolean) => void
}

export const hasTableEditor = () => document.querySelector('[data-table-editor]') !== null

export function CosmeticsWorkspacePage({ workspace, selectWorkspace }: Props) {
  const [blocked, setBlocked] = useState(false)
  const [columnSelections, setColumnSelections] = useContext(ColumnSelections)
  const { query } = useWorkspaces()
  const items = query.data?.workspaces
  const primary = items?.find(({ is_primary }) => is_primary)?.uuid
  const selected = items?.some(({ uuid }) => uuid === workspace)
  const client = useQueryClient()
  const mutations = { mutationKey: cosmeticsKey(workspace) }
  const pending = useIsMutating(mutations) > 0
  const protect = () => client.isMutating(mutations) > 0 || hasTableEditor()
  useBlocker({
    shouldBlockFn: ({ current, next }) => {
      if (current.pathname === next.pathname && current.search.workspace === next.search.workspace)
        return false
      if (!protect()) {
        setBlocked(false)
        return false
      }
      setBlocked(true)
      return true
    },
    enableBeforeUnload: protect,
  })
  useEffect(() => {
    if (workspace === undefined && primary) selectWorkspace(primary, true)
  }, [workspace, primary, selectWorkspace])
  const refetch = query.refetch
  const onUnavailable = useCallback(() => void refetch(), [refetch])
  const onColumnSelection = useCallback(
    (uuids: string[] | undefined) => {
      if (workspace) setColumnSelections((previous) => ({ ...previous, [workspace]: uuids }))
    },
    [workspace, setColumnSelections],
  )

  if (!items) {
    return query.isError ? (
      <div role="alert" className="grid justify-items-start gap-2 px-3 py-5 sm:px-8">
        {query.error.message}
        <Button onClick={onUnavailable}>Повторить</Button>
      </div>
    ) : (
      <p role="status" className="flex items-center gap-2 px-3 py-5 text-muted-foreground sm:px-8">
        <LoaderCircle aria-hidden className="size-5 motion-safe:animate-spin" />
        Загрузка воркспейсов…
      </p>
    )
  }

  return (
    <div className="flex h-full min-h-0 flex-col">
      {blocked && (
        <div
          role="alert"
          data-workspace-switch
          className="flex shrink-0 flex-wrap items-center gap-2 px-3 pt-3 text-destructive sm:px-8"
        >
          {pending
            ? 'Дождитесь завершения сохранения и повторите переход.'
            : 'Сохраните или отмените правки в таблице, затем повторите переход.'}
          <Button variant="ghost" onClick={() => setBlocked(false)}>
            Отменить переход
          </Button>
        </div>
      )}
      {selected ? (
        <CosmeticsPage
          key={workspace}
          workspace={workspace}
          onUnavailable={onUnavailable}
          columnUuids={workspace ? columnSelections[workspace] : undefined}
          onColumnSelection={onColumnSelection}
        />
      ) : (
        workspace !== undefined && (
          <div role="alert" className="grid justify-items-start gap-2 px-3 py-5 sm:px-8">
            Воркспейс недоступен. Выберите один из своих воркспейсов.
            {primary && <Button onClick={() => selectWorkspace(primary)}>Открыть основной</Button>}
          </div>
        )
      )}
    </div>
  )
}
