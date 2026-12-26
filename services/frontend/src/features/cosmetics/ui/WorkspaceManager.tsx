import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Button } from '@/ui/primitives/Button'
import { Drawer } from '@/ui/primitives/Drawer'
import { Input } from '@/ui/primitives/Input'
import { Select } from '@/ui/primitives/Select'
import type { Workspace, WorkspaceCommand } from '../services/workspaces'

export const workspaceLabel = (workspace: Workspace) =>
  workspace.name + (workspace.is_primary ? ' (основной)' : '')

type Operation = { action: 'create' } | { action: 'rename' | 'delete'; workspace: Workspace }

interface Props {
  items: Workspace[]
  busy: boolean
  error?: string
  close: () => void
  reset: () => void
  submit: (cmd: WorkspaceCommand, done?: () => void) => void
}

export function WorkspaceManager({ items, busy, error, close, reset, submit }: Props) {
  const [operation, setOperation] = useState<Operation>()
  const {
    register,
    handleSubmit,
    reset: resetForm,
    formState: { errors },
  } = useForm({
    defaultValues: { name: '', replacement: '' },
  })

  function show(op?: Operation) {
    reset()
    resetForm({ name: op?.action === 'rename' ? op.workspace.name : '', replacement: '' })
    setOperation(op)
  }

  const confirm = handleSubmit(({ name, replacement }) => {
    if (!operation) return
    if (operation.action === 'create') submit({ action: 'create', name }, () => show())
    else if (operation.action === 'rename')
      submit({ action: 'rename', uuid: operation.workspace.uuid, name }, () => show())
    else
      submit(
        { action: 'delete', uuid: operation.workspace.uuid, replacement: replacement || undefined },
        () => show(),
      )
  })

  return (
    <Drawer
      open
      onOpenChange={(open) => {
        if (!open && !busy) close()
      }}
      title="Воркспейсы"
      description="У каждого воркспейса своя таблица косметики. База знаний общая."
      footer={
        <Button variant="outline" disabled={busy} onClick={close}>
          Готово
        </Button>
      }
    >
      {operation ? (
        <form className="grid gap-4" onSubmit={confirm}>
          {operation.action === 'delete' ? (
            <>
              <h3>Удалить «{operation.workspace.name}»?</h3>
              <p>Таблица косметики, её колонки и значения будут удалены.</p>
              {operation.workspace.is_primary && (
                <label>
                  Новый основной
                  <Select
                    {...register('replacement', { required: 'Выберите новый основной воркспейс' })}
                  >
                    <option value="">Выберите воркспейс</option>
                    {items
                      .filter(({ uuid }) => uuid !== operation.workspace.uuid)
                      .map((item) => (
                        <option key={item.uuid} value={item.uuid}>
                          {workspaceLabel(item)}
                        </option>
                      ))}
                  </Select>
                </label>
              )}
            </>
          ) : (
            <label>
              Название
              <Input
                autoFocus
                {...register('name', {
                  validate: (value) => {
                    const length = Array.from(value.trim()).length
                    return (length >= 1 && length <= 100) || 'Введите название от 1 до 100 символов'
                  },
                })}
              />
            </label>
          )}
          {(errors.name || errors.replacement) && (
            <p role="alert" className="text-destructive">
              {errors.name?.message ?? errors.replacement?.message}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" disabled={busy} onClick={() => show()}>
              Отмена
            </Button>
            <Button
              variant={operation.action === 'delete' ? 'danger' : 'primary'}
              disabled={busy || (operation.action === 'delete' && items.length <= 1)}
            >
              {operation.action === 'create'
                ? 'Создать'
                : operation.action === 'rename'
                  ? 'Сохранить'
                  : 'Удалить'}
            </Button>
          </div>
        </form>
      ) : (
        <div className="grid gap-4">
          <ul className="grid gap-2">
            {items.map((item) => (
              <li key={item.uuid} className="grid gap-2 rounded-xl border p-3">
                <strong className="wrap-anywhere">{workspaceLabel(item)}</strong>
                <div className="flex flex-wrap gap-1">
                  <Button
                    disabled={busy}
                    variant="ghost"
                    onClick={() => show({ action: 'rename', workspace: item })}
                  >
                    Переименовать
                  </Button>
                  {!item.is_primary && (
                    <Button
                      disabled={busy}
                      variant="ghost"
                      onClick={() => {
                        reset()
                        submit({ action: 'primary', uuid: item.uuid })
                      }}
                    >
                      Сделать основным
                    </Button>
                  )}
                  <Button
                    disabled={busy || items.length <= 1}
                    variant="ghost"
                    onClick={() => show({ action: 'delete', workspace: item })}
                  >
                    Удалить
                  </Button>
                </div>
              </li>
            ))}
          </ul>
          {items.length === 1 && (
            <p className="text-sm text-muted-foreground">Последний воркспейс удалить нельзя.</p>
          )}
          <Button
            className="justify-self-start"
            onClick={() => show({ action: 'create' })}
            disabled={busy}
          >
            Создать воркспейс
          </Button>
        </div>
      )}
      {error && (
        <p role="alert" className="mt-4 text-destructive">
          {error}
        </p>
      )}
    </Drawer>
  )
}
