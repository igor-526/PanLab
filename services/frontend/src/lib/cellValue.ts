import { formatDateTime } from './dateTime'
import type { FieldType, Value } from '@/types/table'

export function formatCellValue(type: FieldType, value: Value) {
  if (value === null) return 'Пусто'
  if (type === 'boolean') return value ? 'Да' : 'Нет'
  if (type === 'date' || type === 'time' || type === 'datetime')
    return formatDateTime(type, String(value))
  return type === 'decimal' ? String(value).replace('.', ',') : String(value)
}
