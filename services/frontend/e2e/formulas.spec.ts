import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'
import type { TableData, Value } from '../src/types/table'

test('формулы через UI и API с сохранением черновика и пересчётом', async ({ page }) => {
  test.setTimeout(90_000)
  await page.clock.setFixedTime(new Date('2027-01-10T12:00:00Z'))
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
  const data = async (): Promise<TableData & { formula_context: string }> => {
    const response = await page.request.get(api)
    expect(response.status()).toBe(200)
    return response.json()
  }
  const style = { hint: '', align: 'left', bold: false, italic: false, underline: false }
  const plain = { header: style, cell: style, fill: null, editable: true }
  const packaging = 'Срок годности'
  const opening = 'Дата открытия'
  const months = 'Срок после открытия, мес.'
  const price = 'Цена'
  const volume = 'Объём, мл'
  const expiry = 'Фактический срок годности'
  const unit = 'Цена за мл'
  const dialog = page.getByRole('dialog')
  const openSettings = async (title: string) => {
    const target = page.getByRole('button', { name: 'Меню колонки ' + title, exact: true })
    await target.evaluate((el) => el.scrollIntoView({ inline: 'end' }))
    await target.click()
    await page.getByRole('menuitem', { name: 'Настройки' }).click()
  }
  const post = (path: string, body: object) => page.request.post(path, { data: body })
  for (const [title, type] of [
    [packaging, 'date'],
    [opening, 'date'],
    [months, 'integer'],
    [price, 'decimal'],
    [volume, 'integer'],
  ]) {
    expect((await post(api + '/columns', { ...plain, title, type })).status()).toBe(204)
  }
  for (const name of ['Открыт', 'Закрыт', 'Нет срока'])
    expect((await post(api + '/rows', { name })).status()).toBe(204)

  const column = (table: TableData, title: string) => {
    const result = table.columns.find((item) => item.title === title)
    if (!result) throw new Error('Колонка не найдена: ' + title)
    return result
  }
  const row = (table: TableData, name: string) => {
    const result = table.rows.find((item) => item.values.name === name)
    if (!result) throw new Error('Строка не найдена: ' + name)
    return result
  }
  const setValue = async (table: TableData, name: string, title: string, value: Value) => {
    const key = column(table, title).key
    const response = await post(row(table, name).endpoints[key]!, { [key]: value })
    expect(response.status()).toBe(204)
  }
  const initial = await data()
  await setValue(initial, 'Открыт', packaging, '2027-02-15')
  await setValue(initial, 'Открыт', opening, '2027-01-31')
  await setValue(initial, 'Открыт', months, 1)
  await setValue(initial, 'Открыт', price, 375)
  await setValue(initial, 'Открыт', volume, 50)
  await setValue(initial, 'Закрыт', packaging, '2027-02-15')
  await setValue(initial, 'Закрыт', price, 100)
  await setValue(initial, 'Закрыт', volume, 0)
  await setValue(initial, 'Нет срока', opening, '2027-01-31')
  await setValue(initial, 'Нет срока', price, 100)

  const oldRule = 'date("2027-01-01")'
  const original = await post(api + '/columns', {
    ...plain,
    title: expiry,
    type: 'date',
    editable: false,
    formula: { expression: oldRule, context: initial.formula_context },
  })
  expect(original.status()).toBe(204)
  const expiryRule =
    'ifelse(is_empty(col("Дата открытия")), col("Срок годности"), add_months(col("Дата открытия"), col("Срок после открытия, мес.")))'
  const before = await data()
  const saved = column(before, expiry)
  const preview = await post(api + '/columns/formula-preview', {
    context: before.formula_context,
    expression: expiryRule,
    type: 'date',
    column: saved.uuid,
    revision: saved.formula?.revision,
  })
  expect(preview.status()).toBe(200)
  expect((await preview.json()).rows).toEqual(
    expect.arrayContaining([
      expect.objectContaining({ name: 'Открыт', value: '2027-02-28', issue: null }),
      expect.objectContaining({ name: 'Закрыт', value: '2027-02-15', issue: null }),
      expect.objectContaining({
        name: 'Нет срока',
        value: null,
        issue: { kind: 'empty', message: expect.stringContaining(months) },
      }),
    ]),
  )
  expect(row(await data(), 'Открыт').values[saved.key]).toBe('2027-01-01')

  await page.reload()
  await openSettings(expiry)
  const editor = dialog.getByRole('textbox', { name: 'Формула' })
  await expect(editor).toHaveValue(oldRule)
  await editor.fill(expiryRule)
  await dialog.getByRole('button', { name: 'Проверить', exact: true }).click()
  await expect(dialog.getByText('28.02.2027')).toBeVisible()
  expect(row(await data(), 'Открыт').values[saved.key]).toBe('2027-01-01')
  await dialog.getByRole('button', { name: 'Сохранить', exact: true }).click()
  await expect(dialog).toBeHidden()
  await page.reload()
  await expect(page.getByRole('cell', { name: '28.02.2027' })).toBeVisible()
  await expect(page.getByRole('cell', { name: /Пусто.*Срок после открытия/ })).toBeVisible()
  await openSettings(expiry)
  await expect(editor).toHaveValue(column(await data(), expiry).formula!.expression)
  await expect(editor).toHaveValue(/add_months/)
  await dialog.getByRole('button', { name: 'Отмена', exact: true }).click()
  const revised = await data()
  expect(column(revised, expiry).formula?.revision).toBe(2)
  expect(row(revised, 'Открыт').endpoints[saved.key]).toBeUndefined()
  await setValue(revised, 'Открыт', months, 0)
  await page.reload()
  await expect(page.getByRole('cell', { name: '31.01.2027' }).first()).toBeVisible()

  await page.getByRole('button', { name: 'Добавить колонку' }).click()
  await dialog.getByLabel('Название').fill(unit)
  await dialog.getByLabel('Способ заполнения').selectOption('formula')
  await dialog.getByLabel('Тип результата').selectOption('decimal')
  await dialog.getByText('Источники формулы').click()
  const source = dialog.getByRole('combobox', { name: 'Колонка', exact: true })
  await expect(source).toBeVisible()
  await source.selectOption(column(revised, price).uuid)
  await dialog.getByRole('button', { name: 'Вставить ссылку' }).click()
  const priceReference = 'col("Цена", "' + column(revised, price).uuid + '")'
  await expect(editor).toHaveValue(priceReference)
  await editor.fill(priceReference + ' / col("Объём, мл")')
  await dialog.getByRole('button', { name: 'Проверить', exact: true }).click()
  await expect(dialog.getByText('7,5', { exact: true })).toBeVisible()
  await expect(dialog.getByText(/Ошибка.*ноль/)).toBeVisible()
  expect((await data()).columns.map(({ title }) => title)).not.toContain(unit)
  await dialog.getByRole('button', { name: 'Создать', exact: true }).click()
  await expect(dialog).toBeHidden()
  const after = await data()
  const unitColumn = column(after, unit)
  expect(row(after, 'Открыт').values[unitColumn.key]).toBe(7.5)
  expect(row(after, 'Закрыт').formula_issues[unitColumn.key]?.kind).toBe('error')
  expect(row(after, 'Нет срока').formula_issues[unitColumn.key]?.kind).toBe('empty')
  const result = page.getByRole('cell', { name: '7,5', exact: true })
  await expect(result).toBeVisible()
  await expect(result.getByRole('button')).toHaveCount(0)
  await expect(page.getByRole('img', { name: 'Формула', exact: true })).toHaveCount(2)

  await openSettings(expiry)
  const revisedDraft = 'date("2027-04-01")'
  await editor.fill(revisedDraft)
  const latest = await data()
  expect(
    (
      await post(api + '/columns/' + saved.uuid, {
        ...plain,
        title: expiry,
        type: 'date',
        editable: false,
        formula: {
          expression: oldRule,
          context: latest.formula_context,
          revision: column(latest, expiry).formula?.revision,
        },
      })
    ).status(),
  ).toBe(204)
  const save = dialog.getByRole('button', { name: 'Сохранить', exact: true })
  await save.click()
  await expect(dialog.getByRole('alert')).toHaveText(/Формула уже изменилась/)
  await expect(editor).toHaveValue(revisedDraft)
  expect(column(await data(), expiry).formula?.expression).toBe(oldRule)
  await dialog.getByRole('button', { name: 'Обновить данные формулы' }).click()
  await expect(dialog.getByText(oldRule, { exact: true })).toBeVisible()
  await dialog.getByRole('button', { name: 'Принять обновлённые данные' }).click()
  await expect(save).toBeDisabled()
  await expect(editor).toHaveValue(revisedDraft)
  await dialog.getByRole('button', { name: 'Проверить', exact: true }).click()
  await expect(dialog.getByText('01.04.2027').first()).toBeVisible()
  await save.click()
  await expect(dialog).toBeHidden()
  expect(column(await data(), expiry).formula).toEqual({
    expression: revisedDraft,
    revision: 4,
  })

  const current = await data()
  const expressions = ['date("2027-05-01")', 'date("2027-06-01")']
  const competing = await Promise.all(
    expressions.map((expression) =>
      post(api + '/columns/' + saved.uuid, {
        ...plain,
        title: expiry,
        type: 'date',
        editable: false,
        formula: { expression, context: current.formula_context, revision: 4 },
      }),
    ),
  )
  const statuses = competing.map((response) => response.status())
  expect([...statuses].sort()).toEqual([204, 400])
  expect(await competing[statuses.indexOf(400)]!.json()).toEqual({ detail: expect.any(String) })
  expect(column(await data(), expiry).formula).toEqual({
    expression: expressions[statuses.indexOf(204)],
    revision: 5,
  })
})
