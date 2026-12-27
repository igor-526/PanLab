import { Dialog } from 'radix-ui'
import { useForm } from 'react-hook-form'
import { caseFold } from 'unicode-case-folding'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'
import type { PresetCommand, PresetSnapshot, PresetSummary } from '../services/presets'

export type PresetOperation =
  | { kind: 'create'; snapshot: PresetSnapshot }
  | { kind: 'rename' | 'delete'; preset: PresetSummary }

interface Props {
  operation: PresetOperation
  items: PresetSummary[]
  busy: boolean
  error?: string
  close: () => void
  restoreFocus: () => void
  submit: (command: PresetCommand) => void
}

const titles = {
  create: 'Сохранить пресет',
  rename: 'Переименовать пресет',
  delete: 'Удалить пресет',
}
function trimName(name: string) {
  // eslint-disable-next-line no-control-regex
  return name.replace(/^[\p{White_Space}\u001c-\u001f]+|[\p{White_Space}\u001c-\u001f]+$/gu, '')
}

export function PresetDialog({
  operation,
  items,
  busy,
  error,
  close,
  restoreFocus,
  submit,
}: Props) {
  const preset = operation.kind === 'create' ? undefined : operation.preset
  const form = useForm({ defaultValues: { name: preset?.name ?? '' } })
  const deleting = operation.kind === 'delete'
  const confirm = form.handleSubmit(({ name }) => {
    if (operation.kind === 'delete') submit({ action: 'delete', uuid: operation.preset.uuid })
    if (operation.kind === 'rename')
      submit({ action: 'rename', uuid: operation.preset.uuid, name: trimName(name) })
    if (operation.kind === 'create')
      submit({ action: 'create', snapshot: operation.snapshot, name: trimName(name) })
  })
  function validate(raw: string) {
    const name = trimName(raw)
    const size = Array.from(name).length
    if (!size || size > 63) return 'Введите название от 1 до 63 символов'
    if (items.some((item) => item.uuid !== preset?.uuid && caseFold(item.name) === caseFold(name)))
      return 'Пресет с таким названием уже существует'
    return true
  }
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open && !busy) close()
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-black/35" />
        <Dialog.Content
          data-table-editor
          onCloseAutoFocus={(event) => {
            event.preventDefault()
            restoreFocus()
          }}
          className="fixed top-1/2 left-1/2 z-50 max-h-[90dvh] w-[94vw] max-w-sm -translate-1/2 overflow-y-auto rounded-2xl border bg-card p-5 shadow-xl"
        >
          <Dialog.Title>{titles[operation.kind]}</Dialog.Title>
          <Dialog.Description className="mt-1 wrap-anywhere text-muted-foreground">
            {deleting
              ? 'Удалить «' + preset?.name + '»?'
              : 'До 63 символов. Название должно быть уникальным в воркспейсе.'}
          </Dialog.Description>
          <form onSubmit={confirm} className="mt-4 grid gap-4">
            {!deleting && (
              <label className="grid gap-1">
                Название
                <Input
                  disabled={busy}
                  aria-invalid={!!form.formState.errors.name}
                  {...form.register('name', { validate })}
                />
              </label>
            )}
            {(form.formState.errors.name?.message || error) && (
              <p role="alert" className="text-sm text-destructive">
                {form.formState.errors.name?.message ?? error}
              </p>
            )}
            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" disabled={busy} onClick={close}>
                Отмена
              </Button>
              <Button type="submit" variant={deleting ? 'danger' : 'primary'} disabled={busy}>
                {deleting ? 'Удалить' : 'Сохранить'}
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
