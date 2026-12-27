import { useEffect, useRef, useState } from 'react'
import {
  Plus,
  Columns3,
  Trash2,
  Settings2,
  Pencil,
  ArrowUpDown,
  ListFilter,
  FilterX,
  LoaderCircle,
  ListChecks,
} from 'lucide-react'
import { Input } from '@/ui/primitives/Input'
import { Button } from '@/ui/primitives/Button'
import { IconButton } from '@/ui/primitives/IconButton'
import { DataTable, Action } from '@/ui/table/DataTable'
import { useNearEnd } from '@/hooks/useNearEnd'
import { buildFilter, buildSort, newGroup } from '@/lib/tableQuery'
import {
  emptySpec,
  type GroupDraft,
  type SortDraft,
  type TableQuerySpec,
  type TotalRule,
} from '@/types/tableQuery'
import { useCosmetics } from '../hooks/useCosmetics'
import { SheetDialog, type Operation } from '../ui/SheetDialog'
import { FilterDrawer } from '../ui/FilterDrawer'
import { SortDrawer } from '../ui/SortDrawer'
import { ColumnsDrawer } from '../ui/ColumnsDrawer'
import { TotalsRow } from '../ui/TotalsRow'
import { isColumnSelectionUnavailable, type Command } from '../services/cosmetics'

// Первая группа создаётся пустой, условия добавляет пользователь.
const firstGroup = (): GroupDraft => newGroup()

export function CosmeticsPage({
  workspace,
  onUnavailable,
  columnUuids,
  onColumnSelection,
}: {
  workspace?: string
  onUnavailable?: () => void
  columnUuids?: string[]
  onColumnSelection: (uuids: string[] | undefined) => void
}) {
  const [operation, setOperation] = useState<Operation>()
  // Применённый запрос уходит на сервер, черновики живут, пока открыта страница, и переживают закрытие панелей.
  const [applied, setApplied] = useState<TableQuerySpec>(emptySpec)
  const [search, setSearch] = useState('')
  const searchTimer = useRef<ReturnType<typeof setTimeout>>(undefined)
  useEffect(() => () => clearTimeout(searchTimer.current), [])
  const [filterDraft, setFilterDraft] = useState<GroupDraft[]>(() => [firstGroup()])
  const [sortDraft, setSortDraft] = useState<SortDraft[]>([])
  const [drawer, setDrawer] = useState<'filter' | 'sort' | 'columns'>()
  const [checked, setChecked] = useState<Set<string>>(() => new Set())
  const [drawerError, setDrawerError] = useState<string>()
  const [totalRules, setTotalRules] = useState<TotalRule[]>([])
  const filtered = !!applied.search || applied.filter.groups.length > 0
  const spec = {
    ...applied,
    column_uuids: columnUuids,
    totals: filtered && totalRules.length ? totalRules : undefined,
  }
  const { query, data, change, unavailable, catalog, restart } = useCosmetics(spec, workspace)
  useEffect(() => {
    if (unavailable) onUnavailable?.()
  }, [unavailable, onUnavailable])
  const staleSelection = isColumnSelectionUnavailable(query.error)
  const freshCatalog = catalog.isSuccess && !catalog.isFetching ? catalog.data : undefined
  useEffect(() => {
    if (!staleSelection || !freshCatalog || !columnUuids) return
    const available = new Set(freshCatalog.columns.map((column) => column.uuid))
    const remaining = columnUuids.filter((uuid) => available.has(uuid))
    if (remaining.length !== columnUuids.length) onColumnSelection(remaining)
  }, [staleSelection, freshCatalog, columnUuids, onColumnSelection])
  const busy = query.isFetching || change.isPending || (staleSelection && catalog.isFetching)
  const refresh = () => {
    if (staleSelection) void catalog.refetch()
    else void query.refetch()
  }
  const more = useNearEnd<HTMLDivElement>(
    () => void query.fetchNextPage(),
    query.hasNextPage && !busy && !query.isError,
    data?.rows.length,
  )
  function open(op: Operation) {
    if (busy) return
    change.reset()
    setOperation(op)
  }
  function submit(cmd: Command) {
    if (busy) return
    change.mutate(cmd, { onSuccess: () => setOperation(undefined) })
  }
  function toggle(kind: 'filter' | 'sort', show: boolean) {
    setDrawerError(undefined)
    setDrawer(show ? kind : undefined)
  }
  function applyFilter() {
    const built = buildFilter(filterDraft, data?.columns ?? [])
    if (!built.ok) return setDrawerError(built.error)
    setApplied((spec) => ({ ...spec, filter: { groups: built.value } }))
    toggle('filter', false)
  }
  function applySort() {
    const built = buildSort(sortDraft, data?.columns ?? [])
    if (!built.ok) return setDrawerError(built.error)
    setApplied((spec) => ({ ...spec, sort: built.value }))
    toggle('sort', false)
  }
  function openColumns() {
    setChecked(new Set(columnUuids ?? data?.columns.map((column) => column.uuid)))
    setDrawer('columns')
  }
  function applyColumns() {
    if (!data) return
    const additional = data.columns.filter((column) => column.key !== 'name')
    const selected = additional.filter((column) => checked.has(column.uuid))
    const uuids =
      selected.length === additional.length ? undefined : selected.map((column) => column.uuid)
    restart({ ...spec, column_uuids: uuids })
    onColumnSelection(uuids)
    setDrawer(undefined)
  }
  function scheduleSearch(value: string) {
    setSearch(value)
    clearTimeout(searchTimer.current)
    searchTimer.current = setTimeout(() => {
      setApplied((spec) => ({ ...spec, search: value || undefined }))
    }, 1000)
  }
  function reset() {
    clearTimeout(searchTimer.current)
    setSearch('')
    setApplied(emptySpec)
    setTotalRules([])
    setFilterDraft([firstGroup()])
    setSortDraft([])
  }
  const queryError = staleSelection && catalog.isFetching ? null : query.error
  const error =
    queryError ?? (change.variables?.action !== 'save' && !operation ? change.error : null)
  const active = filtered || applied.sort.length > 0
  const visible = data?.visible_column_uuids && new Set(data.visible_column_uuids)
  const visibleColumns = data?.columns.filter((column) => !visible || visible.has(column.uuid))
  return (
    <section className="grid min-w-0 grid-cols-1 gap-5 px-3 py-5 sm:px-8 sm:py-8">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="mr-auto flex items-center gap-3 text-2xl sm:text-3xl">
          Косметика
          {data && (
            <span
              className="rounded-full bg-accent px-3 py-1 text-sm tabular-nums"
              aria-label={'Всего средств ' + data.total}
            >
              {data.total}
            </span>
          )}
        </h1>
        <Input
          type="search"
          aria-label="Поиск по наименованию"
          placeholder="Поиск по наименованию"
          className="w-full sm:w-56"
          value={search}
          onChange={(event) => scheduleSearch(event.target.value)}
        />
        <div className="flex w-full flex-wrap gap-2 sm:w-auto">
          <Button
            className="grow px-2 sm:px-4"
            disabled={busy || !data}
            onClick={() => open({ kind: 'row' })}
          >
            <Plus />
            Добавить средство
          </Button>
          <Button
            className="grow px-2 sm:px-4"
            variant="outline"
            disabled={busy || !data}
            onClick={() => open({ kind: 'column' })}
          >
            <Columns3 />
            Добавить колонку
          </Button>
          <IconButton label="Сортировка" onClick={() => toggle('sort', true)}>
            <ArrowUpDown />
          </IconButton>
          <IconButton label="Фильтрация" onClick={() => toggle('filter', true)}>
            <ListFilter />
          </IconButton>
          <Button variant="outline" disabled={busy || !data} onClick={openColumns}>
            <ListChecks />
            Колонки
          </Button>
          <IconButton label="Сбросить фильтры и сортировку" onClick={reset}>
            <FilterX />
          </IconButton>
        </div>
      </div>
      {busy && (
        <p role="status" className="flex items-center gap-2 text-muted-foreground">
          <LoaderCircle aria-hidden className="size-5 motion-safe:animate-spin" />
          {change.isPending ? 'Сохранение…' : 'Загрузка средств…'}
        </p>
      )}
      {error && (
        <p role="alert" className="text-destructive">
          {error.message}{' '}
          <Button variant="ghost" onClick={refresh}>
            Обновить таблицу
          </Button>
        </p>
      )}
      {data && visibleColumns && (
        <>
          <DataTable
            {...data}
            columns={visibleColumns}
            busy={busy}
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
            pin={(c) => {
              if (!busy) change.mutate({ action: 'pin', uuid: c.uuid, pinned: !c.pinned })
            }}
            order={(uuids) => {
              if (busy) return
              const reordered = uuids.values()
              change.mutate({
                action: 'order',
                uuids: data.columns
                  .filter((column) => column.movable)
                  .map((column) =>
                    !visible || visible.has(column.uuid) ? reordered.next().value! : column.uuid,
                  ),
              })
            }}
            refresh={refresh}
            save={async (row, c, value) => {
              if (busy) throw new Error('Дождитесь обновления таблицы')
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
          {filtered && (
            <TotalsRow
              columns={data.columns}
              totals={data.totals}
              rules={totalRules}
              change={setTotalRules}
            />
          )}
          <div ref={more} aria-hidden className="h-px" />
          {!data.rows.length && (
            <div className="mx-auto max-w-sm py-12 text-center">
              <h3>{active ? 'Ничего не найдено' : 'Пока нет средств'}</h3>
              <p className="mt-2 text-muted-foreground">
                {active
                  ? 'Измените условия фильтрации или сбросьте их.'
                  : 'Добавьте первое средство. Для объёма, срока годности и других свойств создайте колонки.'}
              </p>
            </div>
          )}
        </>
      )}
      <FilterDrawer
        open={drawer === 'filter'}
        onOpenChange={(show) => toggle('filter', show)}
        columns={data?.columns ?? []}
        draft={filterDraft}
        change={setFilterDraft}
        clear={() => {
          setFilterDraft([firstGroup()])
          setDrawerError(undefined)
        }}
        apply={applyFilter}
        error={drawerError}
      />
      <SortDrawer
        open={drawer === 'sort'}
        onOpenChange={(show) => toggle('sort', show)}
        columns={data?.columns ?? []}
        draft={sortDraft}
        change={setSortDraft}
        clear={() => {
          setSortDraft([])
          setDrawerError(undefined)
        }}
        apply={applySort}
        error={drawerError}
      />
      <ColumnsDrawer
        open={drawer === 'columns'}
        close={() => setDrawer(undefined)}
        columns={data?.columns ?? []}
        checked={checked}
        change={setChecked}
        apply={applyColumns}
      />
      {operation && data && (
        <SheetDialog
          op={operation}
          workspace={workspace}
          table={data}
          refresh={async () => {
            const result = await query.refetch({ throwOnError: true })
            return result.data!.pages.at(-1)!
          }}
          busy={busy}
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
