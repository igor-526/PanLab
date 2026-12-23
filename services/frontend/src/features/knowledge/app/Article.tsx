import { useBlocker } from '@tanstack/react-router'
import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { Pencil, Check } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { useArticle } from '../hooks/useKnowledge'

const Markdown = lazy(() =>
  import('../ui/Markdown').then((module) => ({ default: module.Markdown })),
)

export function Article({
  uuid,
  name,
  onEditing,
}: {
  uuid: string
  name?: string
  onEditing: (editing: boolean) => void
}) {
  const [editing, setEditing] = useState(false)
  const [dirty, setDirty] = useState(false)
  const read = useRef<(() => string) | null>(null)
  const confirmLeave = () =>
    !dirty || window.confirm('В статье есть несохранённые изменения. Уйти без сохранения?')
  useBlocker({ disabled: !dirty, shouldBlockFn: () => !confirmLeave(), enableBeforeUnload: dirty })
  useEffect(() => {
    onEditing(editing)
    return () => onEditing(false)
  }, [editing, onEditing])
  function close() {
    setEditing(false)
    setDirty(false)
  }
  const { query, save } = useArticle(uuid, editing, close)
  if (query.isPending) return <p role="status">Загрузка статьи…</p>
  if (!query.data)
    return (
      <div role="alert">
        <p>{query.error.message}</p>
        <Button onClick={() => void query.refetch()}>Повторить</Button>
      </div>
    )
  return (
    <article className="min-h-96 rounded-2xl border bg-card md:flex md:h-full md:min-h-0 md:flex-col md:overflow-auto">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b p-4 sm:px-6">
        <h2 className="min-w-0 wrap-anywhere">{name ?? query.data.name}</h2>
        {editing ? (
          <div className="flex items-center gap-1">
            <Button
              variant="ghost"
              disabled={save.isPending}
              onClick={() => {
                if (confirmLeave()) close()
              }}
            >
              Отмена
            </Button>
            <Button
              disabled={!dirty || save.isPending}
              onClick={() => {
                if (read.current) save.mutate(read.current())
              }}
            >
              <Check aria-hidden />
              {save.isPending ? 'Сохранение…' : 'Сохранить'}
            </Button>
          </div>
        ) : (
          <Button
            disabled={query.isFetching}
            variant="secondary"
            onClick={() => {
              save.reset()
              setEditing(true)
            }}
          >
            <Pencil aria-hidden />
            Редактировать
          </Button>
        )}
      </div>
      {editing && save.error && (
        <p role="alert" className="px-5 py-2 text-destructive">
          {save.error.message}
        </p>
      )}
      {!editing && query.error && (
        <p role="alert" className="px-5 py-2 text-destructive">
          {query.error.message}
        </p>
      )}
      {!editing && !query.data.markdown ? (
        <p className="p-6 text-muted-foreground">Статья пока пуста.</p>
      ) : (
        <div inert={save.isPending} className="md:min-h-48 md:flex-1 md:overflow-auto">
          <Suspense
            fallback={
              <p role="status" className="p-6">
                Загрузка текста…
              </p>
            }
          >
            <Markdown
              key={String(editing)}
              value={query.data.markdown}
              editing={editing}
              read={read}
              onDirty={setDirty}
            />
          </Suspense>
        </div>
      )}
    </article>
  )
}
