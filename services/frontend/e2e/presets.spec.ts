import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

test('применяет пресет и закрепляет панель, шапку и итоги при догрузке строк', async ({ page }) => {
  test.setTimeout(120_000)
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  await page.goto('/register')
  for (const [field, value] of Object.entries({
    first_name: 'Анна',
    last_name: 'Волкова',
    email: randomUUID() + '@example.com',
    password: randomUUID(),
  })) {
    await page.locator('input[name="' + field + '"]').fill(value)
  }
  await button('Создать аккаунт').click()
  await expect(page.getByText('Пока нет средств')).toBeVisible()

  const api = '/api/cosmetics'
  const name = '00000000-0000-0000-0000-000000000000'
  const style = { hint: '', align: 'left', bold: false, italic: false, underline: false }
  for (const title of ['Цена', 'Объём', 'Зона']) {
    const response = await page.request.post(api + '/columns', {
      data: { title, type: 'text', header: style, cell: style, editable: true, fill: null },
    })
    expect(response.status()).toBe(204)
  }
  const table = await page.request.get(api)
  expect(table.status()).toBe(200)
  const { columns } = (await table.json()) as { columns: { title: string; uuid: string }[] }
  for (let index = 1; index <= 52; index++) {
    const label = 'Крем ' + String(index).padStart(2, '0')
    expect((await page.request.post(api + '/rows', { data: { name: label } })).status()).toBe(204)
  }
  const saved = await page.request.post(api + '/presets', {
    data: {
      name: 'Уход',
      filter: {
        groups: [
          {
            logic: null,
            conditions: [{ logic: null, column: name, operator: 'contains', value: 'Крем' }],
          },
        ],
      },
      sort: [{ column: name, direction: 'asc' }],
      column_uuids: ['Зона', 'Объём'].map(
        (title) => columns.find((item) => item.title === title)!.uuid,
      ),
      totals: [
        { column: name, function: 'count' },
        { column: name, function: 'count_distinct' },
      ],
    },
  })
  expect(saved.status()).toBe(200)
  const { uuid } = await saved.json()
  await page.reload()
  await expect(button('Наименование, Крем 01')).toBeVisible()

  const headers = page.getByRole('columnheader')
  const originalOrder = columns.map((column) => column.title)
  await expect(headers).toHaveText(originalOrder)
  await button('Пресеты').click()
  await button('Сохранить пресет').click()
  const dialog = page.getByRole('dialog', { name: 'Сохранить пресет' })
  await dialog.getByRole('textbox', { name: 'Название' }).fill('Все колонки')
  const creation = page.waitForResponse((item) => {
    return new URL(item.url()).pathname === api + '/presets' && item.request().method() === 'POST'
  })
  await dialog.getByRole('button', { name: 'Сохранить', exact: true }).click()
  const created = await creation
  expect(created.status()).toBe(200)
  const savedAll = await page.request.get(api + '/presets/' + (await created.json()).uuid)
  expect(await savedAll.json()).toMatchObject({
    column_uuids: columns.map((column) => column.uuid),
  })
  await expect(dialog).toBeHidden()
  const reordered = await page.request.post(api + '/columns/order', {
    data: {
      uuids: columns
        .filter((column) => column.uuid !== name)
        .map((column) => column.uuid)
        .reverse(),
    },
  })
  expect(reordered.status()).toBe(204)
  await page.reload()
  await expect(headers).toHaveText([originalOrder[0]!, ...originalOrder.slice(1).reverse()])
  await button('Пресеты').click()
  await button('Все колонки').click()
  await expect(headers).toHaveText(originalOrder)

  const search = page.getByRole('searchbox')
  await search.fill('тонер')
  await button('Пресеты: Все колонки').click()
  const picker = page.getByRole('dialog', { name: 'Пресеты воркспейса' })
  await expect(picker).toBeInViewport()
  await expect(picker.getByRole('listitem').last()).toHaveText('Сохранить пресет')
  const request = page.waitForRequest((item) => {
    return (
      new URL(item.url()).pathname === api + '/query' && item.postDataJSON()?.preset_id === uuid
    )
  })
  await picker.getByRole('button', { name: 'Уход', exact: true }).click()
  expect((await request).postDataJSON()).toEqual({
    preset_id: uuid,
    pagination: { limit: 50, offset: 0 },
  })
  await expect(search).toHaveValue('')
  const heading = page.getByRole('heading', { name: /Косметика/ })
  const header = page.getByRole('columnheader', { name: /Наименование/ })
  await expect(page.getByRole('columnheader')).toHaveText(['Наименование', 'Зона', 'Объём'])
  const total = page.getByRole('row', { name: 'Итоги по фильтру' })
  const distinct = button('Итог Наименование, Различных, 52')
  await expect(button('Итог Наименование, Количество, 52')).toBeVisible()
  await expect(distinct).toBeVisible()
  const top = Promise.all([heading.boundingBox(), header.boundingBox(), total.boundingBox()])
  const region = page.getByRole('region', { name: 'Коллекция средств' })
  await region.evaluate((element) => {
    element.scrollTop = element.scrollHeight
  })
  await expect(button('Наименование, Крем 52')).toBeAttached()
  const before = await top
  const after = await Promise.all([
    heading.boundingBox(),
    header.boundingBox(),
    total.boundingBox(),
  ])
  expect(after.map((box) => box?.y)).toEqual(before.map((box) => box?.y))
  await expect(total).toContainText('52')

  await button('Пресеты: Уход').click()
  await button('Сохранить пресет').click()
  await dialog.getByRole('textbox', { name: 'Название' }).fill('Копия')
  await dialog.getByRole('button', { name: 'Сохранить', exact: true }).click()
  await expect(dialog).toBeHidden()
  await button('Пресеты: Уход').click()
  await expect(picker.getByRole('button', { name: 'Копия', exact: true })).toBeVisible()
  await page.keyboard.press('Escape')

  await button('Итог Наименование, Количество, 52').click()
  await expect(page.getByRole('menuitemradio', { name: 'Различных' })).toHaveCount(0)
  const edit = page.waitForRequest((item) => {
    return (
      new URL(item.url()).pathname === api + '/query' &&
      item.postDataJSON()?.totals?.[0]?.function === 'min'
    )
  })
  await page.getByRole('menuitemradio', { name: 'Минимум' }).click()
  expect((await edit).postDataJSON().totals).toEqual([
    { column: name, function: 'min' },
    { column: name, function: 'count_distinct' },
  ])
  await expect(button('Итог Наименование, Минимум, Крем 01')).toBeVisible()
  await expect(distinct).toBeVisible()
})
