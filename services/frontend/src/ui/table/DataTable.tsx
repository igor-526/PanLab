import {
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type CSSProperties,
  type ReactNode,
} from 'react'
import { DropdownMenu as Menu, Tooltip } from 'radix-ui'
import { Ellipsis, ChevronDown, Pin, Check } from 'lucide-react'
import type { TableData, Column, Row, Value } from '@/types/table'
import { Cell, styleFor, Hint } from './Cell'

interface Props extends TableData {
  busy?: boolean
  caption: string
  rowLabel: (row: Row) => string
  rowActions: (row: Row) => ReactNode
  columnActions: (column: Column) => ReactNode
  pin: (column: Column) => void
  order: (uuids: string[]) => void
  save: (row: Row, column: Column, value: Value) => Promise<void>
  refresh: () => void
  summary?: (column: Column) => ReactNode
  summaryLabel?: string
  footer?: ReactNode
  scrollVersion?: string
}
const desktop = '(hover:hover) and (pointer:fine)'
function subscribe(change: () => void) {
  const query = window.matchMedia?.(desktop)
  query?.addEventListener('change', change)
  return () => query?.removeEventListener('change', change)
}
export function Action({
  children,
  onSelect,
  danger = false,
}: {
  children: ReactNode
  onSelect: () => void
  danger?: boolean
}) {
  return (
    <Menu.Item
      onSelect={onSelect}
      className={
        'flex min-h-11 cursor-pointer items-center gap-2 rounded-md px-3 outline-none data-highlighted:bg-muted ' +
        (danger ? 'text-destructive' : '')
      }
    >
      {children}
    </Menu.Item>
  )
}

function Actions({
  label,
  children,
  show,
  toggle,
  header = false,
  busy = false,
}: {
  label: string
  children: ReactNode
  show?: boolean
  toggle?: (open: boolean) => void
  header?: boolean
  busy?: boolean
}) {
  const [open, setOpen] = useState(false)
  if (busy && open) setOpen(false)
  return (
    <Menu.Root open={!busy && (show ?? open)} onOpenChange={toggle ?? setOpen}>
      <Menu.Trigger
        aria-label={label}
        disabled={busy}
        className="grid size-11 shrink-0 place-items-center rounded-lg text-muted-foreground -outline-offset-2 hover:bg-accent"
      >
        {header ? <ChevronDown size={17} /> : <Ellipsis size={18} />}
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Content
          align="end"
          collisionPadding={8}
          className="z-20 max-h-[var(--radix-dropdown-menu-content-available-height)] min-w-48 overflow-y-auto rounded-xl border bg-card p-1 font-normal text-foreground shadow-lg"
        >
          {children}
        </Menu.Content>
      </Menu.Portal>
    </Menu.Root>
  )
}
function foreground(hex: string) {
  const [r, g, b] = [1, 3, 5]
    .map((start) => parseInt(hex.slice(start, start + 2), 16) / 255)
    .map((n) => (n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4))
  return r! * 0.2126 + g! * 0.7152 + b! * 0.0722 > 0.179 ? 'black' : 'white'
}
export function DataTable({
  columns,
  rows,
  caption,
  busy = false,
  rowLabel,
  rowActions,
  columnActions,
  pin,
  order,
  save,
  refresh,
  summary,
  summaryLabel,
  footer,
  scrollVersion,
}: Props) {
  const region = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    if (region.current) region.current.scrollTop = 0
  }, [scrollVersion])
  const mouse = useSyncExternalStore(
    subscribe,
    () => window.matchMedia?.(desktop)?.matches ?? false,
  )
  const [menu, setMenu] = useState<string>()
  const [wasBusy, setWasBusy] = useState(busy)
  if (wasBusy !== busy) {
    setWasBusy(busy)
    if (busy) setMenu(undefined)
  }
  const width = columns.length === 1 ? '100%' : 'clamp(9rem,41vw,16rem)'
  let pinned = 0
  const layout = columns.map((column, i) => {
    const left = column.pinned ? pinned++ : 0
    const size = i === 0 ? width : 'clamp(10rem,49vw,14rem)'
    const style: CSSProperties = { width: size, minWidth: size, maxWidth: size }
    if (column.pinned) {
      style.position = 'sticky'
      style.left =
        left === 0 ? 0 : 'calc(' + width + ' + ' + (left - 1) + ' * clamp(10rem,49vw,14rem))'
      style.zIndex = 1
    }
    return style
  })
  return (
    <Tooltip.Provider delayDuration={300}>
      <div
        ref={region}
        className="min-h-0 min-w-0 flex-1 overflow-auto overscroll-contain rounded-2xl border bg-card"
        role="region"
        aria-label={caption}
        tabIndex={0}
      >
        <table
          className={'w-full table-fixed border-separate border-spacing-0'}
          aria-label={caption}
          aria-busy={busy}
        >
          <thead className="sticky top-0 z-10">
            <tr>
              {columns.map((c, i) => (
                <th
                  key={c.uuid}
                  className="border-r bg-muted p-0 last:border-r-0"
                  style={layout[i]}
                  draggable={!busy && mouse && c.movable}
                  onDragStart={(e) => {
                    if (!busy) e.dataTransfer.setData('text/plain', c.uuid)
                  }}
                  onDragOver={(e) => {
                    if (!busy && mouse && c.movable) e.preventDefault()
                  }}
                  onDrop={(e) => {
                    e.preventDefault()
                    const ids = columns
                      .filter((column) => column.movable)
                      .map((column) => column.uuid)
                    const id = e.dataTransfer.getData('text/plain')
                    if (busy || !mouse || !ids.includes(id) || id === c.uuid || !c.movable) return
                    const target = ids.indexOf(c.uuid)
                    ids.splice(ids.indexOf(id), 1)
                    ids.splice(target, 0, id)
                    order(ids)
                  }}
                  onContextMenu={(e) => {
                    if (!busy && c.configurable) {
                      e.preventDefault()
                      setMenu(c.uuid)
                    }
                  }}
                >
                  <div className="flex min-h-12 items-center gap-1 pl-3 pr-1">
                    {c.pinned && (
                      <Pin
                        aria-label="Закреплено"
                        className="shrink-0 text-muted-foreground"
                        size={14}
                      />
                    )}
                    {c.formula && (
                      <span
                        role="img"
                        aria-label="Формула"
                        className="shrink-0 text-sm text-muted-foreground"
                      >
                        ƒx
                      </span>
                    )}
                    <Hint hint={c.header.hint}>
                      <span
                        style={styleFor(c.header)}
                        tabIndex={c.header.hint ? 0 : undefined}
                        className="min-w-0 flex-1 truncate"
                      >
                        {c.title}
                      </span>
                    </Hint>
                    {c.configurable && (
                      <Actions
                        busy={busy}
                        label={'Меню колонки ' + c.title}
                        show={menu === c.uuid}
                        toggle={(open) => setMenu(open ? c.uuid : undefined)}
                        header
                      >
                        <Menu.CheckboxItem
                          checked={c.pinned}
                          onCheckedChange={() => pin(c)}
                          className="flex min-h-11 cursor-pointer items-center justify-between rounded-md px-3 outline-none data-highlighted:bg-muted"
                        >
                          Закрепить
                          <Menu.ItemIndicator>
                            <Check size={16} />
                          </Menu.ItemIndicator>
                        </Menu.CheckboxItem>
                        {columnActions(c)}
                      </Actions>
                    )}
                  </div>
                </th>
              ))}
            </tr>
            {summary && (
              <tr aria-label={summaryLabel}>
                {columns.map((column, index) => (
                  <td
                    key={column.uuid}
                    className="border-y border-r bg-muted p-0 last:border-r-0"
                    style={layout[index]}
                  >
                    {summary(column)}
                  </td>
                ))}
              </tr>
            )}
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.uuid}>
                {columns.map((c, i) => (
                  <td
                    key={c.uuid}
                    className="border-t border-r bg-card p-0 last:border-r-0"
                    style={{
                      ...layout[i],
                      ...(c.fill ? { backgroundColor: c.fill, color: foreground(c.fill) } : {}),
                    }}
                  >
                    <div className={'flex items-center' + (busy ? ' opacity-55' : '')}>
                      <Cell
                        column={c}
                        disabled={busy}
                        value={row.values[c.key]!}
                        issue={row.formula_issues[c.key]}
                        refresh={refresh}
                        onSave={
                          c.editable && row.endpoints[c.key]
                            ? (value) => save(row, c, value)
                            : undefined
                        }
                      />
                      {i === 0 && (
                        <Actions busy={busy} label={'Меню строки ' + rowLabel(row)}>
                          {rowActions(row)}
                        </Actions>
                      )}
                    </div>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {footer}
      </div>
    </Tooltip.Provider>
  )
}
