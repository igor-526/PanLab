import { randomUUID } from 'node:crypto'
import { test, expect } from '@playwright/test'
import type { TableData } from '../src/types/table'

test('пагинация, фильтрация и сортировка в интерфейсе', async ({ page }) => {
  test.setTimeout(100000)
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const dialog = page.getByRole('dialog')
  await page.goto('/register')
  for (const [field, value] of Object.entries({
    first_name: 'Анна',
    last_name: 'Волкова',
    email: randomUUID() + '@example.com',
    password: randomUUID(),
  }))
    await page.locator('input[name="' + field + '"]').fill(value)
  await button('Создать аккаунт').click()
  await expect(page.getByText('Пока нет средств')).toBeVisible()
  for (let i = 1; i <= 60; i++)
    expect(
      (
        await page.request.post('/api/cosmetics/rows', {
          data: { name: 'Средство ' + String(i).padStart(2, '0') },
        })
      ).status(),
    ).toBe(204)
  await page.reload()
  const rows = page.locator('tbody tr')
  await expect(rows).toHaveCount(50)
  await rows.last().scrollIntoViewIfNeeded()
  await expect(rows).toHaveCount(60)
  const data: TableData = await (await page.request.get('/api/cosmetics?limit=1')).json()
  expect(data.total).toBe(60)

  await button('Фильтрация').click()
  await dialog.getByText('Добавить условие').click()
  await dialog.getByLabel('Колонка условия 1.1').selectOption({ label: 'Наименование' })
  await dialog.getByLabel('Действие условия 1.1').selectOption({ label: 'регулярное выражение' })
  await dialog.getByLabel('Значение условия 1.1').fill('5$')
  await dialog.getByText('Применить').click()
  await expect(rows).toHaveCount(6)
  await button('Сортировка').click()
  await dialog.getByText('Добавить', { exact: true }).click()
  await dialog.getByLabel('Колонка 1').selectOption({ label: 'Наименование' })
  await dialog.getByLabel('Направление 1').selectOption({ label: 'Обратная' })
  await dialog.getByText('Применить').click()
  await expect(rows.first()).toContainText('Средство 55')
  await button('Сбросить фильтры и сортировку').click()
  // Исходный запрос берётся из кэша вместе с уже загруженными страницами.
  await expect(rows.first()).toContainText('Средство 01')
  expect(await rows.count()).toBeGreaterThanOrEqual(50)
})
