import { useState } from 'react'
import type { UseFormRegisterReturn } from 'react-hook-form'
import { formatCellValue } from '@/lib/cellValue'
import { Button } from '@/ui/primitives/Button'
import { formulaLength, type Column, type FieldType } from '@/types/table'
import type { useFormulaDraft } from '../hooks/useFormulaDraft'

export const typeLabels: Record<FieldType, string> = {
  integer: 'Целое число',
  decimal: 'Дробное число',
  date: 'Дата',
  time: 'Время',
  datetime: 'Дата и время',
  boolean: 'Логическое',
  text: 'Текст',
  dictionary: 'Справочник',
}

interface Props {
  field: UseFormRegisterReturn<'expression'>
  issue?: string
  draft: ReturnType<typeof useFormulaDraft>
  check: () => void
  insert: (reference: string) => void
  busy: boolean
}

function columnReference(source: Column) {
  const uuid = JSON.stringify(source.uuid)
  // Даже без экранирования одна кодовая точка занимает не больше двух единиц UTF-16.
  if (source.title.length <= formulaLength * 2) {
    const named = `col(${JSON.stringify(source.title)}, ${uuid})`
    if (Array.from(named).length <= formulaLength) return named
  }
  return `col_id(${uuid})`
}

export function FormulaEditor({ field, issue, draft, check, insert, busy }: Props) {
  const [selection, setSelection] = useState('')
  const sources = (draft.candidate ?? draft.active).sources
  const source = sources.find(({ uuid }) => uuid === selection) ?? sources[0]
  const reference = source ? columnReference(source) : ''
  const disabled = busy || draft.pending || draft.refreshing
  return (
    <fieldset className="grid min-w-0 gap-3 rounded-xl border p-3">
      <legend className="px-1 font-semibold">Правило расчёта</legend>
      <a
        className="w-fit text-info underline underline-offset-4"
        href="/formulas.html"
        target="_blank"
        rel="noreferrer"
      >
        Справка по синтаксису (новая вкладка)
      </a>
      <p className="text-sm text-muted-foreground">
        Доступны функции sum, avg, min, max, count, count_distinct, count_true и join по колонке,
        ссылки на другие формулы (ƒx) и условия. Агрегат считается по строкам фильтра и одинаков во
        всех строках.
      </p>
      <label className="grid gap-1">
        Формула
        <textarea
          {...field}
          rows={4}
          spellCheck={false}
          autoCapitalize="off"
          aria-invalid={!!issue}
          className="min-h-28 w-full resize-y rounded-[10px] border border-input bg-card p-3 font-mono text-base sm:text-sm"
        />
      </label>
      {issue && (
        <p role="alert" className="text-destructive">
          {issue}
        </p>
      )}
      {sources.length > 0 && (
        <details className="min-w-0 rounded-lg bg-muted p-3 text-sm">
          <summary className="cursor-pointer">Источники формулы</summary>
          <label className="mt-3 grid min-w-0 gap-1">
            Колонка
            <select
              className="min-h-11 w-full rounded-lg border border-input bg-card px-2"
              value={source?.uuid ?? ''}
              onChange={(event) => setSelection(event.target.value)}
            >
              {sources.map(({ uuid, title, key, type, formula }) => (
                <option key={uuid} value={uuid}>
                  {formula ? 'ƒx ' : ''}
                  {title} · {typeLabels[type]} · {key}
                </option>
              ))}
            </select>
          </label>
          <code className="mt-2 block wrap-anywhere select-all">{reference}</code>
          <Button
            type="button"
            variant="outline"
            className="mt-2"
            onClick={() => insert(reference)}
            disabled={busy || !!draft.candidate}
          >
            Вставить ссылку
          </Button>
        </details>
      )}
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="outline"
          onClick={check}
          disabled={disabled || !!draft.candidate}
        >
          {draft.pending ? 'Проверка…' : 'Проверить'}
        </Button>
        <Button
          type="button"
          variant="ghost"
          onClick={() => void draft.loadLatest()}
          disabled={disabled}
        >
          {draft.refreshing ? 'Обновление…' : 'Обновить данные формулы'}
        </Button>
      </div>
      {draft.refreshError && (
        <p role="alert" className="text-destructive">
          {draft.refreshError}
        </p>
      )}
      {draft.candidate && (
        <div className="grid min-w-0 gap-2 rounded-lg bg-muted p-3 text-sm">
          {draft.deleted ? (
            <p role="status">
              Колонка удалена. Скопируйте черновик, чтобы использовать его в новой колонке.
            </p>
          ) : (
            <>
              <p role="status">
                Данные таблицы изменились. Сверьте черновик с актуальными источниками и сохранённым
                правилом перед повторной проверкой. Правила могли измениться и у формул, на которые
                ссылается этот черновик.
              </p>
              {draft.candidate.saved && (
                <div>
                  <p>Сохранённая формула · версия {draft.candidate.saved.revision}</p>
                  <pre className="mt-1 max-h-40 overflow-auto wrap-anywhere whitespace-pre-wrap">
                    {draft.candidate.saved.expression}
                  </pre>
                </div>
              )}
              <Button
                type="button"
                variant="outline"
                className="whitespace-normal"
                onClick={draft.accept}
              >
                Принять обновлённые данные
              </Button>
            </>
          )}
        </div>
      )}
      {draft.review && !draft.candidate && (
        <p role="status" className="text-sm">
          Проверьте черновик с обновлёнными данными перед сохранением.
        </p>
      )}
      {draft.error && (
        <p role="alert" className="text-destructive">
          {draft.error}
        </p>
      )}
      {draft.data && !draft.candidate && (
        <div
          aria-live="polite"
          className="grid gap-2 rounded-lg bg-muted p-3 text-sm wrap-anywhere"
        >
          <p className="font-semibold">Предпросмотр</p>
          {draft.data.dependencies.length > 0 && (
            <p>
              Зависимости:{' '}
              {draft.data.dependencies
                .map(({ title, formula }) => (formula ? 'ƒx ' : '') + title)
                .join(', ')}
            </p>
          )}
          {draft.data.aggregates.length > 0 && (
            <ul className="grid gap-1 rounded-md border bg-card p-2" aria-label="Агрегаты">
              {draft.data.aggregates.map(({ expression, value, issue }) => (
                <li key={expression} className="grid gap-1 sm:grid-cols-2">
                  <code className="wrap-anywhere">{expression}</code>
                  <span className={issue?.kind === 'error' ? 'text-destructive' : ''}>
                    {issue
                      ? (issue.kind === 'error' ? 'Ошибка. ' : 'Пусто. ') + issue.message
                      : formatCellValue(
                          draft.input!.type === 'integer' ? 'integer' : 'decimal',
                          value,
                        )}{' '}
                    <span className="text-muted-foreground">общее для таблицы</span>
                  </span>
                </li>
              ))}
            </ul>
          )}
          {draft.data.warnings.map((warning) => (
            <p key={warning} role="status" className="text-muted-foreground">
              {warning}
            </p>
          ))}
          {draft.data.rows.length ? (
            <ul className="grid gap-2">
              {draft.data.rows.map(({ uuid, name, value, issue }) => (
                <li key={uuid} className="grid gap-1 sm:grid-cols-2">
                  <span>{name}</span>
                  <span className={issue?.kind === 'error' ? 'text-destructive' : ''}>
                    {issue ? (
                      <>
                        {issue.kind === 'error' ? 'Ошибка' : 'Пусто'}. {issue.message}
                      </>
                    ) : (
                      formatCellValue(draft.input!.type, value)
                    )}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p>Формула прошла проверку. В таблице пока нет средств для предпросмотра.</p>
          )}
        </div>
      )}
    </fieldset>
  )
}
