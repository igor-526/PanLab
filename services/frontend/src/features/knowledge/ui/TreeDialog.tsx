import { Dialog } from 'radix-ui'
import { useForm } from 'react-hook-form'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'
import type { Item, Command, Resource } from '../services/knowledge'

export type Operation =
  | { action: 'create'; resource: Resource }
  | { action: 'move' | 'rename' | 'delete'; resource: Resource; items: Item[] }
type Values = { name: string; folder: string }

export function TreeDialog({
  operation,
  folders,
  busy,
  error,
  onSubmit,
  onClose,
}: {
  operation: Operation
  folders: { uuid: string; path: string }[]
  busy: boolean
  error: string | undefined
  onSubmit: (command: Command) => void
  onClose: () => void
}) {
  const { action, resource } = operation
  const title =
    action === 'create'
      ? resource === 'articles'
        ? 'Новая статья'
        : 'Новая папка'
      : action === 'rename'
        ? 'Переименовать'
        : action === 'delete'
          ? 'Удалить выбранное?'
          : 'Переместить'
  const items = operation.action === 'create' ? [] : operation.items
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Values>({
    defaultValues: { name: action === 'rename' ? items[0]?.name : '', folder: '' },
  })
  const submit = handleSubmit(({ name, folder }) => {
    const uuids = items.map((i) => i.uuid)
    switch (action) {
      case 'create':
        return onSubmit({ action, resource, name: name.trim(), parent_uuid: folder || null })
      case 'rename':
        return onSubmit({ action, resource, name: name.trim(), uuid: items[0]!.uuid })
      case 'move':
        return onSubmit({ action, resource, uuids, target_folder_uuid: folder || null })
      case 'delete':
        return onSubmit({ action, resource, uuids })
    }
  })
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open && !busy) onClose()
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-20 bg-black/35" />
        <Dialog.Content className="fixed top-1/2 left-1/2 z-30 max-h-[90dvh] w-[min(26rem,90vw)] -translate-1/2 overflow-auto rounded-2xl border bg-card p-6 shadow-xl">
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Description className="mt-2 text-muted-foreground">
            {action === 'create' ? (
              'Выберите расположение и введите название.'
            ) : items.length === 1 ? (
              <span className="wrap-anywhere">{items[0]?.name}</span>
            ) : (
              'Выбрано: ' + items.length
            )}
            {action === 'delete' && ' Восстановить данные будет нельзя.'}
          </Dialog.Description>
          <form onSubmit={submit} className="mt-5 grid min-w-0 grid-cols-1 gap-4">
            {(action === 'create' || action === 'rename') && (
              <label className="grid gap-1">
                Название
                <Input
                  {...register('name', {
                    validate: (value) => !!value.trim() || 'Введите название',
                  })}
                  maxLength={255}
                  aria-invalid={!!errors.name}
                />
              </label>
            )}
            {(action === 'move' || action === 'create') && (
              <label className="grid gap-1">
                Расположение
                <select
                  className="h-11 w-full rounded-[10px] border border-input bg-card px-3 text-base sm:text-sm"
                  {...register('folder')}
                >
                  <option value="">Корень</option>
                  {folders.map((f) => (
                    <option key={f.uuid} value={f.uuid}>
                      {f.path}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {(errors.name || error) && (
              <p role="alert" className="text-destructive">
                {errors.name?.message || error}
              </p>
            )}
            <div className="flex flex-wrap justify-end gap-2">
              <Button type="button" variant="ghost" disabled={busy} onClick={onClose}>
                Отмена
              </Button>
              <Button disabled={busy} variant={action === 'delete' ? 'danger' : 'primary'}>
                {busy
                  ? 'Выполняется…'
                  : action === 'create'
                    ? 'Создать'
                    : action === 'delete'
                      ? 'Удалить'
                      : action === 'rename'
                        ? 'Сохранить'
                        : 'Переместить'}
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
