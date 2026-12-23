export type TemporalType = 'date' | 'time' | 'datetime'
const pad = (n: number) => String(n).padStart(2, '0')
function dateKey(date: Date) {
  return [
    String(date.getFullYear()).padStart(4, '0'),
    pad(date.getMonth() + 1),
    pad(date.getDate()),
  ].join('-')
}
function shift(value: string, offset: number) {
  const [hours, minutes] = value.split(':').map(Number)
  const total = (hours! * 60 + minutes! + offset + 1440) % 1440
  return pad(Math.floor(total / 60)) + ':' + pad(total % 60)
}
export function toLocal(type: TemporalType, value: string, now = new Date()) {
  if (!value || type === 'date') return value
  if (type === 'time') return shift(value, -now.getTimezoneOffset())
  const d = new Date(value)
  return dateKey(d) + 'T' + pad(d.getHours()) + ':' + pad(d.getMinutes())
}
export function toUTC(type: TemporalType, value: string, now = new Date()) {
  if (type === 'date') return value
  if (type === 'time') return shift(value, now.getTimezoneOffset())
  const d = new Date(value)
  if (!Number.isFinite(+d) || toLocal(type, d.toISOString()) !== value)
    throw new Error('Проверьте дату и местное время')
  return d.toISOString().replace('.000Z', 'Z')
}
export function formatDateTime(type: TemporalType, value: string, now = new Date()) {
  const local = toLocal(type, value, now)
  if (type === 'time') return local
  const [day, time] = local.split('T')
  for (const [offset, label] of [
    [0, 'сегодня'],
    [-1, 'вчера'],
    [1, 'завтра'],
  ] as const) {
    const date = new Date(now)
    date.setDate(date.getDate() + offset)
    if (dateKey(date) === day) return label + (time ? ' в ' + time : '')
  }
  return day!.split('-').reverse().join('.') + (time ? ' ' + time : '')
}
