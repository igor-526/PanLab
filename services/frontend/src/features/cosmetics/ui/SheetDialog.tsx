import { Dialog } from 'radix-ui'
import { useFieldArray, useForm, useWatch } from 'react-hook-form'
import { ArrowDown, ArrowUp, Bold, Italic, Plus, Trash2, Underline } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'
import {
  type Column,
  type Settings,
  settings,
  fieldType,
  formulaLength,
  validateOptions,
} from '@/types/table'
import type { Command, CosmeticsTable } from '../services/cosmetics'
import { usePreview } from '../hooks/useCosmetics'
import { useFormulaDraft } from '../hooks/useFormulaDraft'
import { FormulaEditor, typeLabels } from './FormulaEditor'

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
  multiple: false,
  options: [],
  title: '',
}
type Fields = Settings & { mode: 'manual' | 'formula'; expression: string }
const select =
  'h-11 w-full rounded-[10px] border border-input bg-card px-3 text-base disabled:opacity-75 sm:h-10 sm:text-sm'
function title(op: Operation) {
  if (op.kind === 'delete') return op.target === 'rows' ? 'Удалить средство?' : 'Удалить колонку?'
  if (op.kind === 'row') return 'Новое средство'
  return !op.column ? 'Новая колонка' : op.rename ? 'Переименовать колонку' : 'Настройки колонки'
}
interface Props {
  op: Operation
  workspace?: string
  busy: boolean
  close: () => void
  submit: (cmd: Command) => void
  table: CosmeticsTable
  refresh: () => Promise<CosmeticsTable>
  error?: string
}
export function SheetDialog({ op, workspace, busy, close, submit, table, refresh, error }: Props) {
  const column = op.kind === 'column' ? op.column : undefined
  const {
    register,
    control,
    handleSubmit,
    setValue,
    setFocus,
    setError,
    clearErrors,
    trigger,
    formState: { errors },
  } = useForm<Fields>({
    defaultValues: {
      ...defaults,
      ...(column && settings.parse(column)),
      options: column?.options ?? [],
      multiple: column?.multiple ?? false,
      mode: column?.formula ? 'formula' : 'manual',
      expression: column?.formula?.expression ?? '',
    },
  })
  const { fields, append, move, remove } = useFieldArray({ control, name: 'options' })
  const selectedType = useWatch({ control, name: 'type' })
  const type = column?.type ?? selectedType
  const mode = useWatch({ control, name: 'mode' })
  const expression = useWatch({ control, name: 'expression' })
  const options = useWatch({ control, name: 'options' })
  const multiple = useWatch({ control, name: 'multiple' })
  const removed = column?.options?.some(({ uuid }) => !options?.some((item) => item.uuid === uuid))
  const narrowed = column?.multiple && !multiple
  const name = useWatch({ control, name: 'title' })
  const fill = useWatch({ control, name: 'fill' })
  const preview = usePreview(op.kind === 'column' ? name.trim() : '', column?.uuid, workspace)
  const showSettings = op.kind === 'column' && !op.rename
  const formula = op.kind === 'column' && (column ? !!column.formula : mode === 'formula')
  const draft = useFormulaDraft(table, column, type, expression, refresh, workspace)
  const formulaBlocked =
    formula && (!!draft.candidate || draft.pending || draft.refreshing || draft.review)
  const confirm = handleSubmit((data) => {
    if (formulaBlocked || (formula && !draft.input)) return
    if (op.kind === 'delete') submit({ action: 'delete', uuid: op.uuid, target: op.target })
    else if (op.kind === 'row') submit({ action: 'add', name: data.title.trim() })
    else {
      const type = column?.type ?? data.type
      const options = data.options ?? []
      if (type === 'dictionary') {
        const labels = options.map(({ label }) => label)
        const issues = validateOptions(labels)
        if (issues.some((issue) => issue !== true)) {
          issues.forEach((issue, index) => {
            if (issue !== true) setError(`options.${index}.label`, { message: issue })
          })
          return
        }
      }
      submit({
        action: 'column',
        settings: {
          ...settings.parse({
            ...data,
            type,
            editable: formula ? false : data.editable,
            multiple: type === 'dictionary' ? !!data.multiple : null,
            options: type === 'dictionary' ? options : null,
          }),
          ...(formula &&
            draft.input && {
              formula: {
                expression: data.expression,
                context: draft.input.context,
                revision: draft.input.revision,
              },
            }),
        },
        uuid: column?.uuid,
      })
    }
  })
  return (
    <Dialog.Root
      modal={!busy}
      open
      onOpenChange={(open) => {
        if (!busy && !open) close()
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-20 bg-black/35" />
        <Dialog.Content
          data-table-editor
          className={
            'fixed top-1/2 left-1/2 z-30 max-h-[90dvh] w-[94vw] -translate-1/2 overflow-y-auto rounded-2xl border bg-card p-5 shadow-xl sm:p-6 ' +
            (showSettings || formula ? 'max-w-2xl' : 'max-w-sm')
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
          <form onSubmit={confirm} className="mt-5">
            <fieldset disabled={busy} className="grid grid-cols-1 gap-4">
              {op.kind !== 'delete' && (
                <div className={showSettings ? 'grid gap-3 sm:grid-cols-2' : ''}>
                  <div>
                    <label>
                      {op.kind === 'row' ? 'Наименование' : 'Название'}
                      <Input
                        {...register('title', {
                          validate: (v) => !!v.trim() || 'Введите название',
                        })}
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
                    <>
                      <label>
                        {formula ? 'Тип результата' : 'Тип'}
                        <select
                          className={select}
                          {...register('type', { onChange: draft.resetPreview })}
                          disabled={!!column}
                        >
                          {fieldType.options
                            .filter((type) => !formula || type !== 'dictionary')
                            .map((type) => (
                              <option key={type} value={type}>
                                {typeLabels[type]}
                              </option>
                            ))}
                        </select>
                      </label>
                      <label>
                        Способ заполнения
                        <select
                          className={select}
                          {...register('mode', {
                            onChange: (e) => {
                              if (e.target.value === 'formula' && type === 'dictionary')
                                setValue('type', 'text')
                              draft.resetPreview()
                            },
                          })}
                          disabled={!!column}
                        >
                          <option value="manual">Вручную</option>
                          <option value="formula">Формула</option>
                        </select>
                      </label>
                    </>
                  )}
                </div>
              )}
              {formula && (
                <FormulaEditor
                  field={register('expression', {
                    validate: (value) => {
                      if (!formula) return true
                      if (!value.trim()) return 'Введите формулу'
                      return (
                        Array.from(value).length <= formulaLength ||
                        'Формула не может превышать 32 768 символов'
                      )
                    },
                    onChange: draft.resetPreview,
                  })}
                  issue={errors.expression?.message}
                  draft={draft}
                  check={() =>
                    void trigger('expression').then((valid) => {
                      if (valid) draft.check()
                    })
                  }
                  insert={(reference) => {
                    const next = expression ? expression + ' ' + reference : reference
                    setValue('expression', next, { shouldValidate: true })
                    setFocus('expression')
                    draft.resetPreview()
                  }}
                  busy={busy}
                />
              )}
              {showSettings && type === 'dictionary' && (
                <fieldset className="grid min-w-0 gap-3 rounded-xl border p-3">
                  <legend className="px-1 font-semibold">Справочник</legend>
                  <label className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      className="size-5 accent-primary"
                      {...register('multiple')}
                    />
                    Разрешить несколько значений
                  </label>
                  <p className="text-sm text-muted-foreground">
                    Пустая ячейка показывает «Не выбрано».
                  </p>
                  {fields.map((field, index) => {
                    const issue = errors.options?.[index]?.label?.message
                    const label = 'Вариант ' + (index + 1)
                    return (
                      <div className="grid gap-1" key={field.id}>
                        <div className="flex min-w-0 items-center gap-1">
                          <Input
                            {...register(`options.${index}.label`, {
                              onChange: () => clearErrors('options'),
                            })}
                            aria-label={label}
                            aria-invalid={!!issue}
                            aria-describedby={issue ? field.id : undefined}
                            placeholder={label}
                          />
                          <Button
                            variant="ghost"
                            className="shrink-0 px-2"
                            type="button"
                            aria-label={'Поднять вариант ' + (index + 1)}
                            disabled={index === 0}
                            onClick={() => {
                              clearErrors('options')
                              move(index, index - 1)
                            }}
                          >
                            <ArrowUp />
                          </Button>
                          <Button
                            variant="ghost"
                            className="shrink-0 px-2"
                            type="button"
                            aria-label={'Опустить вариант ' + (index + 1)}
                            disabled={index === fields.length - 1}
                            onClick={() => {
                              clearErrors('options')
                              move(index, index + 1)
                            }}
                          >
                            <ArrowDown />
                          </Button>
                          <Button
                            variant="danger"
                            className="shrink-0 px-2"
                            type="button"
                            aria-label={'Удалить вариант ' + (index + 1)}
                            onClick={() => {
                              clearErrors('options')
                              remove(index)
                            }}
                          >
                            <Trash2 />
                          </Button>
                        </div>
                        {issue && (
                          <p id={field.id} role="alert" className="text-sm text-destructive">
                            {issue}
                          </p>
                        )}
                      </div>
                    )
                  })}
                  <Button
                    variant="outline"
                    className="justify-self-start"
                    type="button"
                    onClick={() => append({ label: '' })}
                  >
                    <Plus />
                    Добавить вариант
                  </Button>
                  {(removed || narrowed) && (
                    <div role="status" className="grid gap-1 rounded-lg bg-accent p-3 text-sm">
                      {removed && (
                        <p>При сохранении ячейки с удалёнными вариантами будут очищены целиком.</p>
                      )}
                      {narrowed && (
                        <p>
                          При сохранении в остальных ячейках с несколькими вариантами останется
                          первый по порядку справочника.
                        </p>
                      )}
                    </div>
                  )}
                </fieldset>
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
                    {formula ? (
                      <p className="text-sm text-muted-foreground">
                        Расчётные ячейки доступны только для чтения.
                      </p>
                    ) : (
                      <label className="flex items-center gap-2">
                        <input
                          className="size-5 accent-primary"
                          type="checkbox"
                          {...register('editable')}
                        />
                        Разрешить редактирование
                      </label>
                    )}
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
                <Button
                  variant={op.kind === 'delete' ? 'danger' : 'primary'}
                  disabled={busy || formulaBlocked}
                >
                  {busy
                    ? 'Сохранение…'
                    : op.kind === 'delete'
                      ? 'Удалить'
                      : column
                        ? 'Сохранить'
                        : 'Создать'}
                </Button>
              </div>
            </fieldset>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
