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
  SprayCan,
} from 'lucide-react'
import { Input } from '@/ui/primitives/Input'
import { Button } from '@/ui/primitives/Button'
import { IconButton } from '@/ui/primitives/IconButton'
import { DataTable, Action } from '@/ui/table/DataTable'
import { useNearEnd } from '@/hooks/useNearEnd'
import { buildFilter, buildSort, filterDraftFrom, newGroup, newId } from '@/lib/tableQuery'
import {
  emptySpec,
  type GroupDraft,
  type SortDraft,
  type TableQuerySpec,
  type TotalRule,
} from '@/types/tableQuery'
import { useCosmetics } from '../hooks/useCosmetics'
import { usePresets } from '../hooks/usePresets'
import { SheetDialog, type Operation } from '../ui/SheetDialog'
import { FilterDrawer } from '../ui/FilterDrawer'
import { SortDrawer } from '../ui/SortDrawer'
import { ColumnsDrawer } from '../ui/ColumnsDrawer'
import { TotalCell } from '../ui/TotalCell'
import { PresetDialog, type PresetOperation } from '../ui/PresetDialog'
import { PresetPicker } from '../ui/PresetPicker'
import { isColumnSelectionUnavailable, nameColumnUuid, type Command } from '../services/cosmetics'
import type { PresetCommand, PresetSnapshot, PresetSummary } from '../services/presets'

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
  const [presetMenu, setPresetMenu] = useState(false)
  const [presetOperation, setPresetOperation] = useState<PresetOperation>()
  const [activePreset, setActivePreset] = useState<PresetSummary>()
  const [presetColumnOrder, setPresetColumnOrder] = useState<string[]>()
  const presetTrigger = useRef<HTMLButtonElement>(null)
  const presets = usePresets(presetMenu, workspace)
  const filtered = !!applied.search || applied.filter.groups.length > 0
  const spec = {
    ...applied,
    preset_id: activePreset?.uuid,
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
  const busy =
    query.isFetching ||
    change.isPending ||
    presets.select.isPending ||
    (staleSelection && catalog.isFetching)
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
    change.mutate(cmd, {
      onSuccess: () => {
        setOperation(undefined)
        if (
          activePreset &&
          (cmd.action === 'column' || (cmd.action === 'delete' && cmd.target === 'columns'))
        )
          selectPreset(activePreset)
      },
    })
  }
  function toggle(kind: 'filter' | 'sort', show: boolean) {
    setDrawerError(undefined)
    setDrawer(show ? kind : undefined)
  }
  function applyFilter() {
    const built = buildFilter(filterDraft, data?.columns ?? [])
    if (!built.ok) return setDrawerError(built.error)
    setActivePreset(undefined)
    setApplied((spec) => ({ ...spec, filter: { groups: built.value } }))
    toggle('filter', false)
  }
  function applySort() {
    const built = buildSort(sortDraft, data?.columns ?? [])
    if (!built.ok) return setDrawerError(built.error)
    setActivePreset(undefined)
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
    setActivePreset(undefined)
    setPresetColumnOrder(undefined)
    restart({ ...spec, preset_id: undefined, column_uuids: uuids })
    onColumnSelection(uuids)
    setDrawer(undefined)
  }
  function scheduleSearch(value: string) {
    setSearch(value)
    clearTimeout(searchTimer.current)
    searchTimer.current = setTimeout(() => {
      setActivePreset(undefined)
      setApplied((spec) => ({ ...spec, search: value || undefined }))
    }, 1000)
  }
  function reset() {
    clearTimeout(searchTimer.current)
    setSearch('')
    setActivePreset(undefined)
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
  const columns = data?.columns.filter((column) => !visible || visible.has(column.uuid))
  const order = presetColumnOrder ?? data?.visible_column_uuids
  const visibleColumns =
    columns && order
      ? [
          ...order.flatMap((uuid) => columns.find((column) => column.uuid === uuid) ?? []),
          ...columns.filter((column) => !order.includes(column.uuid)),
        ]
      : columns

  function selectPreset(item: PresetSummary) {
    setPresetMenu(false)
    presets.select.mutate(item.uuid, {
      onSuccess: ({ uuid, name, filter, sort, totals, column_uuids }) => {
        clearTimeout(searchTimer.current)
        setSearch('')
        setDrawer(undefined)
        setDrawerError(undefined)
        const uuids = column_uuids?.length ? column_uuids : undefined
        onColumnSelection(uuids)
        setPresetColumnOrder(
          uuids && [nameColumnUuid, ...uuids.filter((id) => id !== nameColumnUuid)],
        )
        setApplied({ filter, sort })
        setFilterDraft(filterDraftFrom(filter.groups, data?.columns ?? []))
        setSortDraft(sort.map((rule) => ({ ...rule, id: newId() })))
        setTotalRules(totals)
        setActivePreset({ uuid, name })
        restart({
          filter,
          sort,
          preset_id: uuid,
          column_uuids: uuids,
          totals: filter.groups.length && totals.length ? totals : undefined,
        })
      },
    })
  }
  function openPreset(op: PresetOperation) {
    presets.edit.reset()
    setPresetMenu(false)
    setPresetOperation(op)
  }
  function createPreset() {
    if (!data || !visibleColumns) return
    const snapshot: PresetSnapshot = structuredClone({
      filter: applied.filter,
      sort: applied.sort,
      column_uuids: visibleColumns.map((column) => column.uuid),
      totals: totalRules,
    })
    openPreset({ kind: 'create', snapshot })
  }
  function submitPreset(command: PresetCommand) {
    if (presets.edit.isPending) return
    presets.edit.mutate(command, {
      onSuccess: () => {
        setPresetOperation(undefined)
        if (command.action !== 'create' && command.uuid === activePreset?.uuid) {
          setActivePreset(
            command.action === 'rename' ? { uuid: command.uuid, name: command.name } : undefined,
          )
        }
      },
    })
  }
  return (
    <section className="flex h-full min-h-0 min-w-0 flex-1 flex-col gap-2 px-3 py-3 sm:gap-3 sm:px-8 sm:py-6">
      <div className="flex shrink-0 flex-wrap items-center gap-2">
        <h1 className="flex shrink-0 items-center gap-2 text-2xl sm:text-3xl">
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
          className="w-auto flex-1 basis-36"
          value={search}
          disabled={presets.select.isPending}
          onChange={(event) => scheduleSearch(event.target.value)}
        />
        <div className="flex w-full flex-wrap items-center gap-2 lg:w-auto">
          <PresetPicker
            trigger={presetTrigger}
            open={presetMenu}
            onOpenChange={setPresetMenu}
            active={activePreset}
            items={presets.list.data ?? []}
            loading={presets.list.isLoading}
            error={presets.list.error?.message}
            retry={() => void presets.list.refetch()}
            disabled={presets.select.isPending || change.isPending}
            canSave={!!data && !busy && !query.isError}
            select={selectPreset}
            create={createPreset}
            rename={(preset) => openPreset({ kind: 'rename', preset })}
            remove={(preset) => openPreset({ kind: 'delete', preset })}
          />
          <IconButton
            label="Добавить средство"
            className="gap-0.5 px-2 [&_svg]:size-4"
            variant="primary"
            disabled={busy || !data}
            onClick={() => open({ kind: 'row' })}
          >
            <Plus aria-hidden />
            <SprayCan aria-hidden />
          </IconButton>
          <IconButton
            label="Добавить колонку"
            className="gap-0.5 px-2 [&_svg]:size-4"
            disabled={busy || !data}
            onClick={() => open({ kind: 'column' })}
          >
            <Plus aria-hidden />
            <Columns3 aria-hidden />
          </IconButton>
          <IconButton
            label="Сортировка"
            disabled={presets.select.isPending}
            onClick={() => toggle('sort', true)}
          >
            <ArrowUpDown />
          </IconButton>
          <IconButton
            label="Фильтрация"
            disabled={presets.select.isPending}
            onClick={() => toggle('filter', true)}
          >
            <ListFilter />
          </IconButton>
          <Button variant="outline" disabled={busy || !data} onClick={openColumns}>
            <ListChecks />
            Колонки
          </Button>
          <IconButton
            label="Сбросить фильтры и сортировку"
            disabled={presets.select.isPending}
            onClick={reset}
          >
            <FilterX />
          </IconButton>
        </div>
      </div>
      {busy && (
        <p role="status" className="flex shrink-0 items-center gap-2 text-muted-foreground">
          <LoaderCircle aria-hidden className="size-5 motion-safe:animate-spin" />
          {presets.select.isPending
            ? 'Загрузка пресета…'
            : change.isPending
              ? 'Сохранение…'
              : 'Загрузка средств…'}
        </p>
      )}
      {presets.select.error && (
        <p role="alert" className="text-destructive">
          {presets.select.error.message}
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
        <DataTable
          {...data}
          columns={visibleColumns}
          busy={busy}
          caption="Коллекция средств"
          scrollVersion={JSON.stringify(spec)}
          summaryLabel="Итоги по фильтру"
          summary={
            filtered
              ? (column) => (
                  <TotalCell
                    column={column}
                    disabled={busy}
                    totals={data.totals}
                    rules={totalRules}
                    change={(rules) => {
                      setActivePreset(undefined)
                      setTotalRules(rules)
                    }}
                  />
                )
              : undefined
          }
          footer={
            <>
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
          }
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
            change.mutate(
              {
                action: 'order',
                uuids: data.columns
                  .filter((column) => column.movable)
                  .map((column) =>
                    !visible || visible.has(column.uuid) ? reordered.next().value! : column.uuid,
                  ),
              },
              {
                onSuccess: () => {
                  setActivePreset(undefined)
                  setPresetColumnOrder(undefined)
                },
              },
            )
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
      {presetOperation && (
        <PresetDialog
          operation={presetOperation}
          items={presets.list.data ?? []}
          busy={presets.edit.isPending}
          error={presets.edit.error?.message}
          close={() => setPresetOperation(undefined)}
          restoreFocus={() => presetTrigger.current?.focus()}
          submit={submitPreset}
        />
      )}
    </section>
  )
}
