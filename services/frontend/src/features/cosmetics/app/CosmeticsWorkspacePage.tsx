import { useCallback, useEffect, useState } from 'react'
import { useBlocker } from '@tanstack/react-router'
import { useIsMutating } from '@tanstack/react-query'
import { Button } from '@/ui/primitives/Button'
import { Select } from '@/ui/primitives/Select'
import { cosmeticsKey } from '../hooks/useCosmetics'
import { useWorkspaces } from '../hooks/useWorkspaces'
import { WorkspaceManager, workspaceLabel } from '../ui/WorkspaceManager'
import { CosmeticsPage } from './CosmeticsPage'

interface Props {
  workspace?: string
  selectWorkspace: (uuid: string, replace?: boolean) => void
}

const hasEditor = () => document.querySelector('[data-table-editor]') !== null

export function CosmeticsWorkspacePage({ workspace, selectWorkspace }: Props) {
  const [managing, setManaging] = useState(false)
  const [blocked, setBlocked] = useState(false)
  const { query, change } = useWorkspaces()
  const items = query.data?.workspaces
  const primary = items?.find(({ is_primary }) => is_primary)?.uuid
  const selected = items?.some(({ uuid }) => uuid === workspace)
  const pending = useIsMutating({ mutationKey: cosmeticsKey(workspace) }) > 0
  const protect = () => pending || hasEditor()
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

  if (!items) {
    return query.isError ? (
      <div role="alert" className="grid justify-items-start gap-2 px-3 py-5 sm:px-8">
        {query.error.message}
        <Button onClick={onUnavailable}>Повторить</Button>
      </div>
    ) : (
      <p role="status" className="px-3 py-5 sm:px-8">
        Загрузка воркспейсов…
      </p>
    )
  }

  return (
    <>
      <div className="flex flex-wrap items-end gap-2 px-3 pt-5 sm:px-8">
        <label className="min-w-0 max-w-full sm:w-64">
          Воркспейс
          <Select
            data-workspace-switch
            value={selected ? workspace : ''}
            onChange={(event) => selectWorkspace(event.target.value)}
          >
            {!selected && (
              <option value="" disabled>
                Выберите воркспейс
              </option>
            )}
            {items.map((item) => (
              <option key={item.uuid} value={item.uuid}>
                {workspaceLabel(item)}
              </option>
            ))}
          </Select>
        </label>
        <Button
          data-workspace-switch
          variant="outline"
          onClick={() => {
            if (protect()) {
              setBlocked(true)
              return
            }
            setBlocked(false)
            change.reset()
            setManaging(true)
          }}
        >
          Управление воркспейсами
        </Button>
      </div>
      {blocked && (
        <div
          role="alert"
          data-workspace-switch
          className="flex flex-wrap items-center gap-2 px-3 pt-3 text-destructive sm:px-8"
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
        <CosmeticsPage key={workspace} workspace={workspace} onUnavailable={onUnavailable} />
      ) : (
        workspace !== undefined && (
          <div role="alert" className="grid justify-items-start gap-2 px-3 py-5 sm:px-8">
            Воркспейс недоступен. Выберите один из своих воркспейсов.
            {primary && <Button onClick={() => selectWorkspace(primary)}>Открыть основной</Button>}
          </div>
        )
      )}
      {managing && (
        <WorkspaceManager
          items={items}
          busy={change.isPending}
          error={change.error?.message}
          reset={change.reset}
          close={() => setManaging(false)}
          submit={(cmd, done) =>
            change.mutate(cmd, {
              onSuccess: (result) => {
                done?.()
                if (cmd.action === 'create' && result) {
                  setManaging(false)
                  selectWorkspace(result.uuid)
                }
              },
            })
          }
        />
      )}
    </>
  )
}
