import type { Column } from '@/types/table'
import { Button } from '@/ui/primitives/Button'
import { Drawer } from '@/ui/primitives/Drawer'

interface Props {
  open: boolean
  close: () => void
  columns: Column[]
  checked: Set<string>
  change: (checked: Set<string>) => void
  apply: () => void
}

export function ColumnsDrawer({ open, close, columns, checked, change, apply }: Props) {
  function toggle(uuid: string, selected: boolean) {
    const next = new Set(checked)
    if (selected) next.add(uuid)
    else next.delete(uuid)
    change(next)
  }

  return (
    <Drawer
      open={open}
      onOpenChange={(show) => {
        if (!show) close()
      }}
      title="Колонки"
      description="Отметьте колонки, которые хотите видеть в таблице."
      footer={
        <>
          <Button variant="outline" onClick={() => change(new Set(columns.map((c) => c.uuid)))}>
            Выбрать все
          </Button>
          <Button onClick={apply}>Применить</Button>
        </>
      }
    >
      <ul className="grid gap-1">
        {columns.map((column) => (
          <li key={column.uuid}>
            <label className="flex min-h-11 items-center gap-3 rounded-md px-2 hover:bg-muted">
              <input
                type="checkbox"
                className="size-4 accent-primary focus-visible:outline-2 focus-visible:outline-ring"
                checked={column.key === 'name' || checked.has(column.uuid)}
                disabled={column.key === 'name'}
                onChange={(event) => toggle(column.uuid, event.target.checked)}
              />
              {column.title}
            </label>
          </li>
        ))}
      </ul>
    </Drawer>
  )
}
