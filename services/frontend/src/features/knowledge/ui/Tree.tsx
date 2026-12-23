import { useMemo, useState } from 'react'
import {
  ChevronRight,
  FilePlus2,
  FileText,
  Folder,
  FolderOpen,
  FolderPlus,
  FolderInput,
  Pencil,
  Trash2,
  X,
} from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import type { Item, Resource } from '../services/knowledge'
import type { Operation } from './TreeDialog'

type Row = Item & { resource: Resource; depth: number; path: string; ancestors: string[] }

export function buildTree(folders: Item[], articles: Item[]) {
  const groups = new Map<string | null, Array<Item & { resource: Resource }>>()
  function add(resource: Resource, item: Item) {
    const group = groups.get(item.parent_uuid) ?? []
    group.push({ ...item, resource })
    groups.set(item.parent_uuid, group)
  }
  for (const resource of ['folders', 'articles'] as const) {
    const items = resource === 'folders' ? folders : articles
    items
      .toSorted((a, b) => a.name.localeCompare(b.name, 'ru', { numeric: true }))
      .forEach((item) => add(resource, item))
  }
  const rows: Row[] = []
  function visit(id: string | null, ancestors: string[], prefix: string) {
    for (const item of groups.get(id) ?? []) {
      const path = prefix + item.name
      rows.push({ ...item, depth: ancestors.length, path, ancestors })
      if (item.resource === 'folders') visit(item.uuid, [...ancestors, item.uuid], path + ' / ')
    }
  }
  visit(null, [], '')
  return rows
}

export function Tree({
  rows,
  active,
  onOpen,
  onOperate,
  editing,
}: {
  rows: Row[]
  active?: string
  editing: boolean
  onOpen: (uuid: string) => void
  onOperate: (operation: Operation) => void
}) {
  const [closed, setClosed] = useState<string[]>([])
  const [selection, setSelection] = useState<{ resource: Resource; ids: string[] }>({
    resource: 'articles',
    ids: [],
  })
  const selected = useMemo(() => new Set(selection.ids), [selection])
  const items = rows.filter((row) => selection.resource === row.resource && selected.has(row.uuid))
  const editingSelected =
    editing && items.some((row) => row.resource === 'articles' && row.uuid === active)
  const toggle = (ids: string[], uuid: string) =>
    ids.includes(uuid) ? ids.filter((id) => id !== uuid) : [...ids, uuid]
  const action = (action: 'rename' | 'delete' | 'move') =>
    onOperate({ action, items, resource: selection.resource })
  return (
    <>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <h1 className="mr-auto text-xl">База знаний</h1>
        <Button
          title="Новая папка"
          aria-label="Новая папка"
          variant="ghost"
          className="w-10 px-0"
          onClick={() => onOperate({ action: 'create', resource: 'folders' })}
        >
          <FolderPlus aria-hidden />
        </Button>
        <Button
          title="Новая статья"
          aria-label="Новая статья"
          className="w-10 px-0"
          onClick={() => onOperate({ action: 'create', resource: 'articles' })}
        >
          <FilePlus2 aria-hidden />
        </Button>
      </div>
      {items.length > 0 && (
        <div className="mb-2 flex flex-wrap items-center gap-1 rounded-xl bg-muted px-1">
          <span role="status" className="mr-auto pl-2 text-xs font-semibold">
            Выбрано: {items.length}
          </span>
          {items.length === 1 && (
            <Button
              aria-label="Переименовать"
              title="Переименовать"
              variant="ghost"
              className="w-10 px-0"
              onClick={() => action('rename')}
            >
              <Pencil aria-hidden />
            </Button>
          )}
          <Button
            aria-label="Переместить"
            title="Переместить"
            variant="ghost"
            className="w-10 px-0"
            onClick={() => action('move')}
          >
            <FolderInput aria-hidden />
          </Button>
          <Button
            aria-label="Удалить"
            title={editingSelected ? 'Завершите редактирование статьи' : 'Удалить'}
            disabled={editingSelected}
            variant="danger"
            className="w-10 px-0"
            onClick={() => action('delete')}
          >
            <Trash2 aria-hidden />
          </Button>
          <Button
            aria-label="Снять выделение"
            title="Снять выделение"
            variant="ghost"
            className="w-10 px-0"
            onClick={() => setSelection({ ...selection, ids: [] })}
          >
            <X aria-hidden />
          </Button>
        </div>
      )}
      {rows.length === 0 ? (
        <div className="mt-4 border-t pt-5 text-muted-foreground">
          <p>Здесь пока пусто.</p>
          <Button
            className="mt-3 w-full"
            variant="outline"
            onClick={() => onOperate({ action: 'create', resource: 'articles' })}
          >
            Создать статью
          </Button>
        </div>
      ) : (
        <ul aria-label="Папки и статьи" className="min-h-12 overflow-auto p-1">
          {rows.map((row) => {
            if (row.ancestors.some((id) => closed.includes(id))) return null
            const folder = row.resource === 'folders'
            const expanded = !closed.includes(row.uuid)
            const Icon = folder ? (expanded ? FolderOpen : Folder) : FileText
            const current = !folder && active === row.uuid
            return (
              <li
                key={row.resource + row.uuid}
                className={`flex items-center rounded-[10px] ${current ? 'bg-accent font-semibold' : 'hover:bg-muted'}`}
              >
                <button
                  title={row.path}
                  className="flex min-h-11 min-w-0 flex-1 items-center gap-2 rounded-[10px] px-1 text-left sm:min-h-10"
                  style={{ paddingLeft: 8 + Math.min(row.depth, 6) * 14 }}
                  aria-expanded={folder ? expanded : undefined}
                  aria-current={current ? 'page' : undefined}
                  onClick={() => (folder ? setClosed(toggle(closed, row.uuid)) : onOpen(row.uuid))}
                >
                  {folder && (
                    <ChevronRight
                      size={14}
                      aria-hidden
                      className={expanded ? 'shrink-0 rotate-90' : 'shrink-0'}
                    />
                  )}
                  <Icon
                    size={16}
                    aria-hidden
                    className={folder ? 'shrink-0 text-ring' : 'shrink-0 text-muted-foreground'}
                  />
                  <span className="truncate">{row.name}</span>
                </button>
                <label className="grid size-10 shrink-0 place-items-center">
                  <input
                    type="checkbox"
                    className="size-4 cursor-pointer accent-ring disabled:cursor-default disabled:opacity-25"
                    aria-label={'Выбрать ' + row.name}
                    disabled={items.length > 0 && selection.resource !== row.resource}
                    checked={selection.resource === row.resource && selected.has(row.uuid)}
                    onChange={() =>
                      setSelection({ resource: row.resource, ids: toggle(selection.ids, row.uuid) })
                    }
                  />
                </label>
              </li>
            )
          })}
        </ul>
      )}
    </>
  )
}
