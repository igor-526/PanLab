import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'
import type { TableData } from '../src/types/table'

test('агрегаты, итоги при фильтре и цепочка формул через UI и API', async ({ page }) => {
  test.setTimeout(120_000)
  await page.goto('/register')
  for (const [field, value] of Object.entries({
    first_name: 'Анна',
    last_name: 'Волкова',
    email: randomUUID() + '@example.com',
    password: randomUUID(),
  }))
    await page.locator('input[name="' + field + '"]').fill(value)
  await page.getByRole('button', { name: 'Создать аккаунт' }).click()
  await expect(page.getByText('Пока нет средств')).toBeVisible()

  const api = '/api/cosmetics'
  type Table = TableData & { formula_context: string }
  const data = async (): Promise<Table> => {
    const response = await page.request.get(api)
    expect(response.status()).toBe(200)
    return response.json()
  }
  const style = { hint: '', align: 'left', bold: false, italic: false, underline: false }
  const plain = { header: style, cell: style, fill: null, editable: true }
  const post = (path: string, body: object) => page.request.post(path, { data: body })
  const dialog = page.getByRole('dialog')
  for (const title of ['Цена', 'Объём'])
    expect((await post(api + '/columns', { ...plain, title, type: 'decimal' })).status()).toBe(204)
  for (const name of ['А', 'Б', 'В', 'Г'])
    expect((await post(api + '/rows', { name })).status()).toBe(204)
  const column = (table: TableData, title: string) =>
    table.columns.find((item) => item.title === title)!
  const initial = await data()
  const values: Record<string, [number | null, number]> = {
    А: [100, 50],
    Б: [300, 100],
    В: [null, 10],
    Г: [60, 20],
  }
  for (const item of initial.rows) {
    const [cost, size] = values[String(item.values.name)]!
    const priceKey = column(initial, 'Цена').key
    const volumeKey = column(initial, 'Объём').key
    if (cost !== null)
      expect((await post(item.endpoints[priceKey]!, { [priceKey]: cost })).status()).toBe(204)
    expect((await post(item.endpoints[volumeKey]!, { [volumeKey]: size })).status()).toBe(204)
  }

  await page.reload()
  // Колонка с агрегатом создаётся через диалог, предпросмотр показывает общее значение отдельно от строк.
  await page.getByRole('button', { name: 'Добавить колонку' }).click()
  await dialog.getByLabel('Название').fill('Доля цены')
  await dialog.getByLabel('Способ заполнения').selectOption('formula')
  await dialog.getByLabel('Тип результата').selectOption('decimal')
  await dialog.getByRole('textbox', { name: 'Формула' }).fill('col("Цена") / sum(col("Цена"))')
  await dialog.getByRole('button', { name: 'Проверить', exact: true }).click()
  const aggregates = dialog.getByRole('list', { name: 'Агрегаты' })
  await expect(aggregates).toContainText('sum(col("Цена"))')
  await expect(aggregates).toContainText('460')
  await expect(aggregates).toContainText('общее для таблицы')
  await dialog.getByRole('button', { name: 'Создать', exact: true }).click()
  await expect(dialog).toBeHidden()
  const share = column(await data(), 'Доля цены')
  expect(share.filterable).toBe(false)

  await page.reload()
  // Цепочка: формула читает формулу. Источник с ƒx виден в списке.
  await page.getByRole('button', { name: 'Добавить колонку' }).click()
  await dialog.getByLabel('Название').fill('Вдвое')
  await dialog.getByLabel('Способ заполнения').selectOption('formula')
  await dialog.getByLabel('Тип результата').selectOption('decimal')
  await dialog.getByText('Источники формулы').click()
  await expect(dialog.getByRole('option', { name: /ƒx\s*Доля цены/ })).toHaveCount(1)
  await dialog.getByRole('textbox', { name: 'Формула' }).fill('col("Доля цены") * 100')
  await dialog.getByRole('button', { name: 'Проверить', exact: true }).click()
  await expect(dialog.getByText(/Зависимости:\s*ƒx Доля цены/)).toBeVisible()
  await dialog.getByRole('button', { name: 'Создать', exact: true }).click()
  await expect(dialog).toBeHidden()
  const chained = await data()
  const percent = column(chained, 'Вдвое')
  expect(chained.rows.find((item) => item.values.name === 'Б')!.values[percent.key]).toBeCloseTo(
    (300 / 460) * 100,
  )

  // Удаление источника отклоняется с перечнем зависимых формул.
  await page.reload()
  const target = page.getByRole('button', { name: 'Меню колонки Цена', exact: true })
  await target.evaluate((el) => el.scrollIntoView({ inline: 'end' }))
  await target.click()
  await page.getByRole('menuitem', { name: 'Удалить колонку' }).click()
  await dialog.getByRole('button', { name: 'Удалить', exact: true }).click()
  await expect(dialog.getByRole('alert')).toContainText('«Доля цены»')
  await expect(dialog.getByRole('alert')).toContainText('«Вдвое»')
  await dialog.getByRole('button', { name: 'Отмена', exact: true }).click()

  // Итоги видны только при фильтре и считаются по всем подходящим строкам.
  await expect(page.getByRole('region', { name: 'Итоги по фильтру' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Фильтрация' }).click()
  await page.getByText('Добавить условие').click()
  await page.getByLabel('Колонка условия 1.1').selectOption('Цена')
  await page.getByLabel('Действие условия 1.1').selectOption({ index: 1 })
  await page.getByLabel('Значение условия 1.1').fill('1')
  await page.getByText('Применить', { exact: true }).click()
  const totals = page.getByRole('region', { name: 'Итоги по фильтру' })
  await expect(totals).toBeVisible()
  await totals.getByRole('button', { name: 'Выбрать итоги' }).click()
  await totals.getByLabel('Цена').selectOption({ label: 'Сумма' })
  await expect(totals).toContainText('Цена: Сумма')
  await expect(totals).toContainText('460')
  expect(await data()).toBeTruthy()

  // Правка ячейки обновляет агрегатные и зависимые значения без ручной перезагрузки.
  await page.getByRole('button', { name: 'Сбросить фильтры и сортировку' }).click()
  await expect(page.getByRole('region', { name: 'Итоги по фильтру' })).toHaveCount(0)
  const edited = await data()
  const priceKey = column(edited, 'Цена').key
  const first = edited.rows.find((item) => item.values.name === 'А')!
  expect((await post(first.endpoints[priceKey]!, { [priceKey]: 1000 })).status()).toBe(204)
  const after = await data()
  const shareKey = column(after, 'Доля цены').key
  expect(after.rows.find((item) => item.values.name === 'А')!.values[shareKey]).toBeCloseTo(
    1000 / 1360,
  )
})
