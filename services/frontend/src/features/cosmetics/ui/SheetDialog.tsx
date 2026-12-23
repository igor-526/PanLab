import { Dialog } from 'radix-ui'
import { useForm, useWatch } from 'react-hook-form'
import { Bold, Italic, Underline } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'
import { type Column, type Settings, settings, fieldType } from '@/types/table'
import type { Command } from '../services/cosmetics'
import { usePreview } from '../hooks/useCosmetics'

export type Operation =
  | { kind: 'row' }
  | { kind: 'column'; column?: Column; rename?: boolean }
  | { kind: 'delete'; title: string; uuid: string; target: 'rows' | 'columns' }
const plain: Settings['cell'] = {
  hint: '',
  align: 'left',
  bold: false,
  italic: false,
  underline: false,
}
const defaults: Settings = {
  header: plain,
  cell: { ...plain },
  fill: null,
  type: 'text',
  editable: true,
  title: '',
}
const labels = {
  integer: 'Целое число',
  decimal: 'Дробное число',
  date: 'Дата',
  time: 'Время',
  datetime: 'Дата и время',
  boolean: 'Логическое',
  text: 'Текст',
}
const select =
  'h-11 w-full rounded-[10px] border border-input bg-card px-3 text-base disabled:opacity-75 sm:h-10 sm:text-sm'
function title(op: Operation) {
  if (op.kind === 'delete') return op.target === 'rows' ? 'Удалить средство?' : 'Удалить колонку?'
  if (op.kind === 'row') return 'Новое средство'
  return !op.column ? 'Новая колонка' : op.rename ? 'Переименовать колонку' : 'Настройки колонки'
}
interface Props {
  op: Operation
  busy: boolean
  close: () => void
  submit: (cmd: Command) => void
  error?: string
}
export function SheetDialog({ op, busy, close, submit, error }: Props) {
  const column = op.kind === 'column' ? op.column : undefined
  const {
    register,
    control,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<Settings>({ defaultValues: column ? settings.parse(column) : defaults })
  const name = useWatch({ control, name: 'title' })
  const fill = useWatch({ control, name: 'fill' })
  const preview = usePreview(op.kind === 'column' ? name.trim() : '', column?.uuid)
  const showSettings = op.kind === 'column' && !op.rename
  const confirm = handleSubmit((data) => {
    if (op.kind === 'delete') submit({ action: 'delete', uuid: op.uuid, target: op.target })
    else if (op.kind === 'row') submit({ action: 'add', name: data.title.trim() })
    else submit({ action: 'column', settings: settings.parse(data), uuid: column?.uuid })
  })
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!busy && !open) close()
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-20 bg-black/35" />
        <Dialog.Content
          className={
            'fixed top-1/2 left-1/2 z-30 max-h-[90dvh] w-[94vw] -translate-1/2 overflow-y-auto rounded-2xl border bg-card p-5 shadow-xl sm:p-6 ' +
            (showSettings ? 'max-w-2xl' : 'max-w-sm')
          }
        >
          <Dialog.Title>{title(op)}</Dialog.Title>
          <Dialog.Description className="mt-1 wrap-anywhere text-muted-foreground">
            {op.kind === 'delete'
              ? '«' +
                op.title +
                '». ' +
                (op.target === 'rows'
                  ? 'Все значения строки будут удалены.'
                  : 'Значения колонки во всех строках будут удалены.')
              : op.kind === 'row'
                ? 'Остальные данные можно заполнить в таблице.'
                : 'Ключ формируется по названию автоматически.'}
          </Dialog.Description>
          <form onSubmit={confirm} className="mt-5 grid grid-cols-1 gap-4">
            {op.kind !== 'delete' && (
              <div className={showSettings ? 'grid gap-3 sm:grid-cols-2' : ''}>
                <div>
                  <label>
                    {op.kind === 'row' ? 'Наименование' : 'Название'}
                    <Input
                      {...register('title', { validate: (v) => !!v.trim() || 'Введите название' })}
                      maxLength={255}
                      aria-invalid={!!errors.title}
                    />
                  </label>
                  {op.kind === 'column' && (
                    <div
                      className="mt-1 text-xs wrap-anywhere text-muted-foreground"
                      aria-live="polite"
                    >
                      Ключ <code>{preview.data?.key ?? (preview.isFetching ? '…' : '—')}</code>
                      {preview.error?.message}
                    </div>
                  )}
                </div>
                {showSettings && (
                  <label>
                    Тип
                    <select className={select} {...register('type')} disabled={!!column}>
                      {fieldType.options.map((type) => (
                        <option key={type} value={type}>
                          {labels[type]}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
              </div>
            )}
            {showSettings && (
              <>
                <div className="grid gap-3 sm:grid-cols-2">
                  {(['header', 'cell'] as const).map((part) => (
                    <fieldset
                      key={part}
                      className="grid min-w-0 grid-cols-1 gap-3 rounded-xl border p-3"
                    >
                      <legend className="px-1 font-semibold">
                        {part === 'header' ? 'Заголовок' : 'Ячейки'}
                      </legend>
                      <label>
                        Подсказка
                        <Input placeholder="Текст при наведении" {...register(`${part}.hint`)} />
                      </label>
                      <label>
                        Выравнивание
                        <select className={select} {...register(`${part}.align`)}>
                          <option value="left">Слева</option>
                          <option value="center">По центру</option>
                          <option value="right">Справа</option>
                        </select>
                      </label>
                      <div className="flex gap-1">
                        {(
                          [
                            ['bold', 'Жирный', Bold],
                            ['italic', 'Курсив', Italic],
                            ['underline', 'Подчёркнутый', Underline],
                          ] as const
                        ).map(([key, label, Icon]) => (
                          <label
                            key={key}
                            title={label}
                            className="grid size-11 cursor-pointer place-items-center rounded-lg border has-checked:bg-accent has-focus-visible:ring-2"
                          >
                            <input
                              type="checkbox"
                              className="sr-only"
                              aria-label={label}
                              {...register(`${part}.${key}`)}
                            />
                            <Icon size={17} />
                          </label>
                        ))}
                      </div>
                    </fieldset>
                  ))}
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label className="flex items-center gap-2">
                    <input
                      className="size-5 accent-primary"
                      type="checkbox"
                      {...register('editable')}
                    />
                    Разрешить редактирование
                  </label>
                  <div className="flex items-center gap-2">
                    <label className="flex items-center gap-2">
                      Заливка
                      <input
                        className="size-10 cursor-pointer"
                        type="color"
                        value={fill ?? '#ffffff'}
                        onChange={(e) => setValue('fill', e.target.value)}
                      />
                    </label>
                    <Button
                      type="button"
                      disabled={!fill}
                      variant="ghost"
                      onClick={() => setValue('fill', null)}
                    >
                      Без заливки
                    </Button>
                  </div>
                </div>
              </>
            )}
            {(error || errors.title) && (
              <p role="alert" className="text-destructive">
                {error || errors.title?.message}
              </p>
            )}
            <div className="flex justify-end gap-2">
              <Button type="button" variant="ghost" disabled={busy} onClick={close}>
                Отмена
              </Button>
              <Button variant={op.kind === 'delete' ? 'danger' : 'primary'} disabled={busy}>
                {busy
                  ? 'Сохранение…'
                  : op.kind === 'delete'
                    ? 'Удалить'
                    : column
                      ? 'Сохранить'
                      : 'Создать'}
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
