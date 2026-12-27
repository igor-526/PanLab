import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { Button } from '@/ui/primitives/Button'
import { Select } from '@/ui/primitives/Select'
import { cosmeticsKey } from '../hooks/useCosmetics'
import { useWorkspaces } from '../hooks/useWorkspaces'
import { WorkspaceManager, workspaceLabel } from '../ui/WorkspaceManager'
import { hasTableEditor } from './CosmeticsWorkspacePage'

const manage = 'manage'

export function WorkspaceSelector() {
  const search = useSearch({ strict: false })
  const { workspace } = search
  const navigate = useNavigate()
  const { query, change } = useWorkspaces()
  const [managing, setManaging] = useState(false)
  const [blocked, setBlocked] = useState<string>()
  const client = useQueryClient()

  const items = query.data?.workspaces
  const selected = workspace ?? items?.find(({ is_primary }) => is_primary)?.uuid
  function select(uuid: string) {
    void navigate({ to: '.', search: { ...search, workspace: uuid } })
  }

  const available = items?.some(({ uuid }) => uuid === selected)

  if (!items)
    return query.isError ? (
      <Button variant="ghost" onClick={() => void query.refetch()}>
        Повторить загрузку воркспейсов
      </Button>
    ) : (
      <p className="text-sm text-muted-foreground">Загрузка воркспейсов…</p>
    )

  return (
    <>
      <Select
        aria-label="Воркспейс"
        data-workspace-switch
        className="max-w-full md:w-56"
        value={available ? selected : ''}
        onChange={(event) => {
          setBlocked(undefined)
          const pending = client.isMutating({ mutationKey: cosmeticsKey(workspace) }) > 0
          if (event.target.value !== manage) {
            select(event.target.value)
          } else if (pending || hasTableEditor()) {
            setBlocked(
              pending
                ? 'Дождитесь завершения сохранения и повторите переход.'
                : 'Сохраните или отмените правки в таблице, затем повторите переход.',
            )
          } else {
            change.reset()
            setManaging(true)
          }
        }}
      >
        {!available && (
          <option value="" disabled>
            Выберите воркспейс
          </option>
        )}
        {items.map((item) => (
          <option key={item.uuid} value={item.uuid}>
            {workspaceLabel(item)}
          </option>
        ))}
        <option value={manage}>Управление воркспейсами</option>
      </Select>
      {blocked && (
        <div role="alert" data-workspace-switch className="text-sm text-destructive">
          {blocked}
          <Button variant="ghost" onClick={() => setBlocked(undefined)}>
            Отменить переход
          </Button>
        </div>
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
                  select(result.uuid)
                }
              },
            })
          }
        />
      )}
    </>
  )
}
