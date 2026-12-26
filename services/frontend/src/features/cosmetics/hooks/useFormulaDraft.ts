import { useState } from 'react'
import { formulaType, type Column, type FieldType } from '@/types/table'
import type { CosmeticsTable, FormulaInput } from '../services/cosmetics'
import { useFormulaPreview } from './useCosmetics'

function snapshot(table: CosmeticsTable, column?: Column) {
  const saved = table.columns.find((item) => item.uuid === column?.uuid)?.formula
  return {
    context: table.formula_context,
    // Источниками служат обычные и формульные колонки, кроме правимой: ссылка на себя образует цикл.
    sources: table.columns.filter((item) => item.uuid !== column?.uuid),
    saved,
  }
}

export function useFormulaDraft(
  table: CosmeticsTable,
  column: Column | undefined,
  type: FieldType,
  expression: string,
  refresh: () => Promise<CosmeticsTable>,
  workspace?: string,
) {
  // Фоновое чтение таблицы не должно менять привязку или ревизию открытого черновика.
  const [active, setActive] = useState(() => snapshot(table, column))
  const [candidate, setCandidate] = useState<typeof active>()
  const [refreshing, setRefreshing] = useState(false)
  const [refreshError, setRefreshError] = useState('')
  const [review, setReview] = useState(false)
  const preview = useFormulaPreview(workspace)
  const parsed = formulaType.safeParse(type)
  const input: FormulaInput | undefined = parsed.success
    ? {
        type: parsed.data,
        expression,
        context: active.context,
        column: column?.uuid,
        revision: active.saved?.revision,
      }
    : undefined
  const variables = preview.variables
  const current =
    variables &&
    input &&
    variables.type === input.type &&
    variables.expression === input.expression &&
    variables.context === input.context &&
    variables.revision === input.revision
  const deleted = !!(column && candidate && !candidate.saved)

  async function loadLatest() {
    setRefreshing(true)
    setRefreshError('')
    try {
      const latest = snapshot(await refresh(), column)
      const changed =
        latest.context !== active.context || latest.saved?.revision !== active.saved?.revision
      setCandidate(changed ? latest : undefined)
    } catch (error) {
      setRefreshError(error instanceof Error ? error.message : 'Не удалось обновить таблицу')
    } finally {
      setRefreshing(false)
    }
  }

  return {
    input,
    active,
    candidate,
    refreshing,
    refreshError,
    deleted,
    review: review && !(current && preview.isSuccess),
    pending: preview.isPending,
    data: current ? preview.data : undefined,
    error: current ? preview.error?.message : undefined,
    resetPreview: preview.reset,
    check: () => {
      if (input) preview.mutate(input)
    },
    loadLatest,
    accept: () => {
      if (!candidate || deleted) return
      setActive(candidate)
      setCandidate(undefined)
      setReview(true)
      preview.reset()
    },
  }
}
