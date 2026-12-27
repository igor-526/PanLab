import { Plus, Trash2 } from 'lucide-react'
import type { Column } from '@/types/table'
import type { ConditionDraft, GroupDraft, Logic } from '@/types/tableQuery'
import { logicLabels, newCondition, newGroup, operatorLabel } from '@/lib/tableQuery'
import { Button } from '@/ui/primitives/Button'
import { Drawer } from '@/ui/primitives/Drawer'
import { Input } from '@/ui/primitives/Input'
import { Select } from '@/ui/primitives/Select'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  columns: Column[]
  draft: GroupDraft[]
  change: (draft: GroupDraft[]) => void
  clear: () => void
  apply: () => void
  error?: string
}
const inputTypes = { date: 'date', time: 'time', datetime: 'datetime-local' } as const

function LogicSelect({
  label,
  value,
  disabled,
  onChange,
}: {
  label: string
  value: Logic | ''
  disabled?: boolean
  onChange: (value: Logic) => void
}) {
  return (
    <Select
      aria-label={label}
      value={value}
      disabled={disabled}
      onChange={(e) => onChange(e.target.value as Logic)}
    >
      <option value="">Логика</option>
      {Object.entries(logicLabels).map(([key, text]) => (
        <option key={key} value={key}>
          {text}
        </option>
      ))}
    </Select>
  )
}

function ValueField({
  column,
  condition,
  label,
  set,
}: {
  column?: Column
  condition: ConditionDraft
  label: string
  set: (value: string | string[]) => void
}) {
  const disabled = !condition.operator
  if (column?.type === 'dictionary')
    return (
      <fieldset disabled={disabled} aria-label={label} className="grid gap-1 disabled:opacity-55">
        {column.options?.map((option) => {
          const chosen = Array.isArray(condition.value) ? condition.value : []
          return (
            <label key={option.uuid} className="flex min-h-11 items-center gap-2 sm:min-h-8">
              <input
                type="checkbox"
                checked={chosen.includes(option.uuid)}
                onChange={(e) =>
                  set(
                    e.target.checked
                      ? [...chosen, option.uuid]
                      : chosen.filter((id) => id !== option.uuid),
                  )
                }
              />
              {option.label}
            </label>
          )
        })}
      </fieldset>
    )
  const text = typeof condition.value === 'string' ? condition.value : ''
  if (column?.type === 'boolean')
    return (
      <Select
        aria-label={label}
        value={text}
        disabled={disabled}
        onChange={(e) => set(e.target.value)}
      >
        <option value="">Значение</option>
        <option value="true">Да</option>
        <option value="false">Нет</option>
      </Select>
    )
  const type =
    column && column.type in inputTypes
      ? inputTypes[column.type as keyof typeof inputTypes]
      : 'text'
  return (
    <Input
      aria-label={label}
      type={type}
      value={text}
      disabled={disabled}
      placeholder="Значение"
      inputMode={
        column?.type === 'integer' ? 'numeric' : column?.type === 'decimal' ? 'decimal' : undefined
      }
      onChange={(e) => set(e.target.value)}
    />
  )
}

export function FilterDrawer({
  open,
  onOpenChange,
  columns,
  draft,
  change,
  clear,
  apply,
  error,
}: Props) {
  const filterable = columns.filter((c) => c.filterable)
  const patchGroup = (id: string, value: Partial<GroupDraft>) =>
    change(draft.map((group) => (group.id === id ? { ...group, ...value } : group)))
  const patchCondition = (group: GroupDraft, id: string, value: Partial<ConditionDraft>) =>
    patchGroup(group.id, {
      conditions: group.conditions.map((item) => (item.id === id ? { ...item, ...value } : item)),
    })
  return (
    <Drawer
      open={open}
      onOpenChange={onOpenChange}
      title="Фильтрация"
      description="Внутри группы «И» связывает условия сильнее, чем «ИЛИ»."
      footer={
        <>
          <Button variant="outline" onClick={clear}>
            Очистить
          </Button>
          <Button onClick={apply}>Применить</Button>
        </>
      }
    >
      <div className="grid gap-3">
        {draft.map((group, g) => (
          <div key={group.id} className="grid gap-3">
            {g > 0 && (
              <LogicSelect
                label={'Логика группы ' + (g + 1)}
                value={group.logic}
                onChange={(logic) => patchGroup(group.id, { logic })}
              />
            )}
            <section
              aria-label={'Группа ' + (g + 1)}
              className="grid gap-3 rounded-2xl border bg-card p-3"
            >
              {group.conditions.map((condition, c) => {
                const column = filterable.find((item) => item.uuid === condition.column)
                const n = g + 1 + '.' + (c + 1)
                const needsLogic = c > 0
                const ready = !needsLogic || !!condition.logic
                return (
                  <div
                    key={condition.id}
                    role="group"
                    aria-label={'Условие ' + n}
                    className="grid items-start gap-2 sm:grid-cols-[6rem_1fr_1fr] "
                  >
                    <LogicSelect
                      label={'Логика условия ' + n}
                      value={condition.logic}
                      disabled={!needsLogic}
                      onChange={(logic) => patchCondition(group, condition.id, { logic })}
                    />
                    <Select
                      aria-label={'Колонка условия ' + n}
                      value={condition.column}
                      disabled={!ready}
                      onChange={(e) =>
                        patchCondition(group, condition.id, {
                          column: e.target.value,
                          operator: '',
                          value: '',
                          savedValue: undefined,
                        })
                      }
                    >
                      <option value="">Колонка</option>
                      {filterable.map((item) => (
                        <option key={item.uuid} value={item.uuid}>
                          {item.title}
                        </option>
                      ))}
                    </Select>
                    <Select
                      aria-label={'Действие условия ' + n}
                      value={condition.operator}
                      disabled={!ready || !column}
                      onChange={(e) =>
                        patchCondition(group, condition.id, {
                          operator: e.target.value as ConditionDraft['operator'],
                          savedValue: undefined,
                        })
                      }
                    >
                      <option value="">Действие</option>
                      {column?.operators.map((operator) => (
                        <option key={operator} value={operator}>
                          {operatorLabel(column, operator)}
                        </option>
                      ))}
                    </Select>
                    <div className="sm:col-span-2 sm:col-start-2">
                      <ValueField
                        column={column}
                        condition={condition}
                        label={'Значение условия ' + n}
                        set={(value) =>
                          patchCondition(group, condition.id, { value, savedValue: undefined })
                        }
                      />
                    </div>
                    <Button
                      variant="ghost"
                      className="justify-self-start px-2 sm:col-start-1 sm:row-start-2"
                      aria-label={'Удалить условие ' + n}
                      onClick={() =>
                        patchGroup(group.id, {
                          conditions: group.conditions.filter((item) => item.id !== condition.id),
                        })
                      }
                    >
                      <Trash2 />
                    </Button>
                  </div>
                )
              })}
              <div className="flex flex-wrap gap-2">
                <Button
                  variant="secondary"
                  disabled={group.conditions.length >= 20}
                  onClick={() =>
                    patchGroup(group.id, { conditions: [...group.conditions, newCondition()] })
                  }
                >
                  <Plus />
                  Добавить условие
                </Button>
                {draft.length > 1 && (
                  <Button
                    variant="ghost"
                    aria-label={'Удалить группу ' + (g + 1)}
                    onClick={() => change(draft.filter((item) => item.id !== group.id))}
                  >
                    <Trash2 />
                    Удалить группу
                  </Button>
                )}
              </div>
            </section>
          </div>
        ))}
        <Button
          variant="outline"
          className="justify-self-start"
          disabled={draft.length >= 10}
          onClick={() => change([...draft, newGroup()])}
        >
          <Plus />
          Добавить группу
        </Button>
        {error && (
          <p role="alert" className="text-destructive">
            {error}
          </p>
        )}
      </div>
    </Drawer>
  )
}
