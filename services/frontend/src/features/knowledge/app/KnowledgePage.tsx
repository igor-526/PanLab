import { useMemo, useState } from 'react'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { BookOpen, ChevronLeft } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { useTree } from '../hooks/useKnowledge'
import { Tree, buildTree } from '../ui/Tree'
import { TreeDialog, type Operation } from '../ui/TreeDialog'
import { Article } from './Article'

export function KnowledgePage() {
  const { article } = useSearch({ from: '/knowledge' })
  const navigate = useNavigate({ from: '/knowledge' })
  const open = (uuid?: string) => void navigate({ search: uuid ? { article: uuid } : {} })
  const [operation, setOperation] = useState<Operation>()
  const [editing, setEditing] = useState(false)
  const [version, setVersion] = useState(0)
  const { folders, articles, mutation } = useTree((command, created) => {
    setOperation(undefined)
    setVersion((v) => v + 1)
    if (command.resource !== 'articles') return
    if (created) open(created)
    if (article && command.action === 'delete' && command.uuids.includes(article)) open()
  })
  const rows = useMemo(
    () => buildTree(folders.data ?? [], articles.data ?? []),
    [folders.data, articles.data],
  )
  const excluded =
    operation?.action === 'move' && operation.resource === 'folders'
      ? operation.items.map((item) => item.uuid)
      : []
  const error = folders.error ?? articles.error
  const current = rows.find((row) => row.resource === 'articles' && row.uuid === article)
  return (
    <div className="grid items-start gap-4 p-4 md:grid-cols-[minmax(19rem,26%)_minmax(0,1fr)] md:gap-6 md:p-6 lg:p-8">
      <aside
        className={`${article ? 'hidden' : 'flex'} min-w-0 flex-col rounded-2xl border bg-card p-4 md:sticky md:top-24 md:flex md:max-h-[calc(100dvh-8rem)] md:min-h-96`}
      >
        {error ? (
          <div role="alert" className="space-y-3">
            <p>{error.message}</p>
            <Button
              variant="outline"
              onClick={() => {
                void folders.refetch()
                void articles.refetch()
              }}
            >
              Повторить
            </Button>
          </div>
        ) : folders.isPending || articles.isPending ? (
          <p role="status">Загрузка дерева…</p>
        ) : (
          <Tree
            key={version}
            rows={rows}
            active={article}
            editing={editing}
            onOpen={open}
            onOperate={(operation) => {
              mutation.reset()
              setOperation(operation)
            }}
          />
        )}
      </aside>
      {operation && (
        <TreeDialog
          operation={operation}
          folders={rows.filter(
            (row) =>
              row.resource === 'folders' &&
              !excluded.includes(row.uuid) &&
              !row.ancestors.some((id) => excluded.includes(id)),
          )}
          busy={mutation.isPending}
          error={mutation.error?.message}
          onSubmit={mutation.mutate}
          onClose={() => setOperation(undefined)}
        />
      )}
      {article ? (
        <div className="min-w-0">
          <Button className="mb-2 px-1 md:hidden" variant="ghost" onClick={() => open()}>
            <ChevronLeft aria-hidden />К дереву
          </Button>
          <Article key={article} uuid={article} name={current?.name} onEditing={setEditing} />
        </div>
      ) : (
        <section className="hidden min-h-96 place-items-center rounded-2xl border bg-card md:grid">
          <div className="p-6 text-center">
            <BookOpen className="mx-auto mb-5 size-12 rounded-xl bg-accent p-3" aria-hidden />
            <h2>Откройте статью</h2>
            <p className="mt-2 text-muted-foreground">
              Выберите её в дереве слева или создайте новую.
            </p>
          </div>
        </section>
      )}
    </div>
  )
}
