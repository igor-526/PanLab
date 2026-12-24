import { useState } from 'react'
import { Plus, Columns3, Trash2, Settings2, Pencil } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { DataTable, Action } from '@/ui/table/DataTable'
import { useCosmetics } from '../hooks/useCosmetics'
import { SheetDialog, type Operation } from '../ui/SheetDialog'
import type { Command } from '../services/cosmetics'

export function CosmeticsPage() {
  const [operation, setOperation] = useState<Operation>()
  const { query, change } = useCosmetics()
  const data = query.data
  const refresh = () => void query.refetch()
  function open(op: Operation) {
    change.reset()
    setOperation(op)
  }
  function submit(cmd: Command) {
    change.mutate(cmd, { onSuccess: () => setOperation(undefined) })
  }
  const error =
    query.error ?? (change.variables?.action !== 'save' && !operation ? change.error : null)
  return (
    <section className="grid min-w-0 grid-cols-1 gap-5 px-3 py-5 sm:px-8 sm:py-8">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="mr-auto flex items-center gap-3 text-2xl sm:text-3xl">
          Косметика
          {data && (
            <span className="rounded-full bg-accent px-3 py-1 text-sm tabular-nums">
              {data.rows.length}
            </span>
          )}
        </h1>
        {data && (
          <div className="flex w-full flex-wrap gap-2 sm:w-auto">
            <Button className="grow px-2 sm:px-4" onClick={() => open({ kind: 'row' })}>
              <Plus />
              Добавить средство
            </Button>
            <Button
              className="grow px-2 sm:px-4"
              variant="outline"
              onClick={() => open({ kind: 'column' })}
            >
              <Columns3 />
              Добавить колонку
            </Button>
          </div>
        )}
      </div>
      {query.isPending && <p role="status">Загрузка средств…</p>}
      {error && (
        <p role="alert" className="text-destructive">
          {error.message}{' '}
          <Button variant="ghost" onClick={refresh}>
            Обновить таблицу
          </Button>
        </p>
      )}
      {data && (
        <>
          <DataTable
            {...data}
            caption="Коллекция средств"
            rowLabel={(row) => String(row.values.name)}
            rowActions={(row) => (
              <Action
                danger
                onSelect={() =>
                  open({
                    kind: 'delete',
                    target: 'rows',
                    uuid: row.uuid,
                    title: String(row.values.name),
                  })
                }
              >
                <Trash2 size={16} />
                Удалить средство
              </Action>
            )}
            columnActions={(column) => (
              <>
                <Action onSelect={() => open({ kind: 'column', column, rename: true })}>
                  <Pencil size={16} />
                  Переименовать
                </Action>
                <Action onSelect={() => open({ kind: 'column', column })}>
                  <Settings2 size={16} />
                  Настройки
                </Action>
                <Action
                  danger
                  onSelect={() =>
                    open({
                      kind: 'delete',
                      target: 'columns',
                      uuid: column.uuid,
                      title: column.title,
                    })
                  }
                >
                  <Trash2 size={16} />
                  Удалить колонку
                </Action>
              </>
            )}
            pin={(c) => change.mutate({ action: 'pin', uuid: c.uuid, pinned: !c.pinned })}
            order={(uuids) => change.mutate({ action: 'order', uuids })}
            refresh={refresh}
            save={async (row, c, value) => {
              if (
                c.key === 'name' &&
                (!String(value ?? '').trim() || [...String(value)].length > 255)
              )
                throw new Error('Введите наименование от 1 до 255 символов')
              await change.mutateAsync({
                action: 'save',
                endpoint: row.endpoints[c.key]!,
                key: c.key,
                value,
              })
            }}
          />
          {!data.rows.length && (
            <div className="mx-auto max-w-sm py-12 text-center">
              <h3>Пока нет средств</h3>
              <p className="mt-2 text-muted-foreground">
                Добавьте первое средство. Для объёма, срока годности и других свойств создайте
                колонки.
              </p>
            </div>
          )}
        </>
      )}
      {operation && data && (
        <SheetDialog
          op={operation}
          table={data}
          refresh={async () => {
            const result = await query.refetch({ throwOnError: true })
            return result.data!
          }}
          busy={change.isPending}
          error={change.error?.message}
          submit={submit}
          close={() => {
            change.reset()
            setOperation(undefined)
          }}
        />
      )}
    </section>
  )
}
