import { expect, it } from 'vitest'
import { formatDateTime, toLocal, toUTC } from './dateTime'
it('сравнивает дни в системном часовом поясе при переходе через Новый год', () => {
  const now = new Date(2027, 0, 1, 12)
  const instant = new Date(2027, 0, 1, 1, 15).toISOString()
  expect(formatDateTime('datetime', instant, now)).toBe('сегодня в 01:15')
  expect(formatDateTime('date', '2026-12-31', now)).toBe('вчера')
  expect(formatDateTime('date', '2026-12-30', now)).toBe('30.12.2026')
  expect(formatDateTime('date', '2027-01-02', now)).toBe('завтра')
  expect(toUTC('datetime', toLocal('datetime', instant))).toBe(instant.replace('.000Z', 'Z'))
})
it('переносит отдельное время через полночь в UTC+3', () => {
  const now = new Date()
  now.getTimezoneOffset = () => -180
  expect(toLocal('time', '22:15', now)).toBe('01:15')
  expect(toUTC('time', '01:15', now)).toBe('22:15')
  expect(() => toUTC('datetime', '2026-02-30T12:31')).toThrow()
})
