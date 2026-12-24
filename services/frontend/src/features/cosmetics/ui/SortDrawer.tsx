import { Plus, Trash2 } from 'lucide-react'
import type { Column } from '@/types/table'
import type { SortDraft } from '@/types/tableQuery'
import { maxSortRules } from '@/types/tableQuery'
import { directionLabels, newId } from '@/lib/tableQuery'
import { Button } from '@/ui/primitives/Button'
import { Drawer } from '@/ui/primitives/Drawer'
import { Select } from '@/ui/primitives/Select'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  columns: Column[]
  draft: SortDraft[]
  change: (draft: SortDraft[]) => void
  clear: () => void
  apply: () => void
  error?: string
}
export function SortDrawer({
  open,
  onOpenChange,
  columns,
  draft,
  change,
  clear,
  apply,
  error,
}: Props) {
  const sortable = columns.filter((c) => c.sortable)
  const patch = (id: string, value: Partial<SortDraft>) =>
    change(draft.map((rule) => (rule.id === id ? { ...rule, ...value } : rule)))
  return (
    <Drawer
      open={open}
      onOpenChange={onOpenChange}
      title="Сортировка"
      description="Правила применяются сверху вниз. Пустые значения всегда в конце."
      footer={
        <>
          <Button variant="outline" onClick={clear}>
            Очистить
          </Button>
          <Button onClick={apply}>Применить</Button>
        </>
      }
    >
      <Button
        variant="secondary"
        disabled={draft.length >= Math.min(maxSortRules, sortable.length)}
        onClick={() => change([...draft, { id: newId(), column: '', direction: 'asc' }])}
      >
        <Plus />
        Добавить
      </Button>
      {draft.length > 0 && (
        <table
          className="mt-4 w-full border-separate border-spacing-y-2"
          aria-label="Правила сортировки"
        >
          <thead>
            <tr className="text-left text-sm text-muted-foreground">
              <th className="w-2/5 font-medium">Направление</th>
              <th className="font-medium">Колонка</th>
              <th className="w-12">
                <span className="sr-only">Действия</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {draft.map((rule, index) => (
              <tr key={rule.id}>
                <td className="pr-2">
                  <Select
                    aria-label={'Направление ' + (index + 1)}
                    value={rule.direction}
                    onChange={(e) =>
                      patch(rule.id, { direction: e.target.value as 'asc' | 'desc' })
                    }
                  >
                    {Object.entries(directionLabels).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </Select>
                </td>
                <td className="pr-2">
                  <Select
                    aria-label={'Колонка ' + (index + 1)}
                    value={rule.column}
                    onChange={(e) => patch(rule.id, { column: e.target.value })}
                  >
                    <option value="">Выберите колонку</option>
                    {sortable
                      .filter(
                        (c) => c.uuid === rule.column || !draft.some((d) => d.column === c.uuid),
                      )
                      .map((c) => (
                        <option key={c.uuid} value={c.uuid}>
                          {c.title}
                        </option>
                      ))}
                  </Select>
                </td>
                <td>
                  <Button
                    variant="ghost"
                    className="px-2"
                    aria-label={'Удалить правило ' + (index + 1)}
                    onClick={() => change(draft.filter((d) => d.id !== rule.id))}
                  >
                    <Trash2 />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {error && (
        <p role="alert" className="mt-3 text-destructive">
          {error}
        </p>
      )}
    </Drawer>
  )
}
