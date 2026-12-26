import { randomUUID } from 'node:crypto'
import { test, expect, type Locator } from '@playwright/test'
import type { TableData } from '../src/types/table'

test.use({ timezoneId: 'Europe/Moscow' })
test('коллекция, колонки, редакторы и системный часовой пояс', async ({ page }, info) => {
  test.setTimeout(100000)
  const mobile = info.project.name === 'mobile'
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const dialog = page.getByRole('dialog')
  const table = page.getByRole('table')
  const api = '/api/cosmetics'
  const data = async (): Promise<TableData> => (await page.request.get(api)).json()
  const click = async (target: Locator) => {
    await target.evaluate((el) => el.scrollIntoView({ inline: 'end' }))
    await target.click()
  }
  const cell = (title: string) =>
    table
      .locator('tbody tr')
      .first()
      .getByRole('button', { name: new RegExp('^' + title + '(,|$)') })
  const menu = async (title: string, action: string) => {
    await click(button('Меню колонки ' + title))
    await page.getByRole('menuitem', { name: action }).click()
  }
  const submit = async (name: string) => {
    await dialog.getByRole('button', { name }).click()
    await expect(dialog).toBeHidden()
  }
  const edit = async (title: string, value: string, how = 'Enter') => {
    await click(cell(title))
    const input = page.getByRole('textbox', { name: title })
    await input.fill(value)
    if (how === 'outside') await page.getByRole('heading').first().click()
    else if (how === 'save') await button('Сохранить').click()
    else await input.press(how)
    await expect(input).toBeHidden()
  }
  await page.clock.setFixedTime(new Date('2027-01-01T09:00:00Z'))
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
  await button('Добавить средство').click()
  await dialog.getByLabel('Наименование').fill('Крем')
  await submit('Создать')
  await edit('Наименование', 'Крем для рук', 'save')
  await edit('Наименование', 'Не сохранять', 'Escape')
  await page.reload()
  await expect(cell('Наименование')).toHaveText('Крем для рук')
  for (const [title, key] of [
    ['Объём, мл', 'obem_ml'],
    ['Объём мл', 'obem_ml_2'],
  ] as const) {
    await button('Добавить колонку').click()
    await dialog.getByLabel('Название').fill(title)
    await dialog.getByLabel('Тип').selectOption('integer')
    await dialog.getByLabel('Подсказка').last().fill('Миллилитры')
    await dialog.getByLabel('Жирный').last().check({ force: true })
    await expect(dialog.locator('code')).toHaveText(key)
    await submit('Создать')
  }
  const before = await data()
  const first = before.columns[1]!
  const { title, type, header, cell: style, editable, fill } = first
  const body = { title, type, header, cell: style, editable, fill }
  const typeChange = () =>
    page.request.post(api + '/columns/' + first.uuid, { data: { ...body, type: 'text' } })
  expect((await typeChange()).status()).toBe(400)
  await edit('Объём, мл', '75')
  await edit('Объём мл', '50')
  expect((await typeChange()).status()).toBe(400)
  await menu(title, 'Переименовать')
  const renamed = 'Объём упаковки, мл'
  await dialog.getByLabel('Название').fill(renamed)
  await submit('Сохранить')
  expect(
    (
      await page.request.post(before.rows[0]!.endpoints.obem_ml!, { data: { obem_ml: 3 } })
    ).status(),
  ).toBe(400)
  expect((await data()).rows[0]!.values).toMatchObject({ obem_upakovki_ml: 75, obem_ml_2: 50 })
  await menu(renamed, 'Настройки')
  await expect(dialog.getByLabel('Тип')).toBeDisabled()
  await dialog.getByLabel('Разрешить редактирование').uncheck()
  await dialog.getByLabel('Курсив').last().check({ force: true })
  await submit('Сохранить')
  await expect(cell(renamed)).toBeDisabled()
  await expect(cell(renamed)).toHaveText('75')
  for (const [title, type] of [
    ['Текст', 'text'],
    ['Вес', 'decimal'],
    ['Есть', 'boolean'],
    ['Момент', 'datetime'],
    ['Дата', 'date'],
    ['Время', 'time'],
  ]) {
    const response = await page.request.post(api + '/columns', {
      data: { ...body, title, type, cell: { ...style, hint: '' } },
    })
    expect(response.status()).toBe(204)
  }
  await page.reload()
  const long = 'Длинное название средства для зимнего ухода'
  await edit('Текст', long, 'outside')
  await expect(cell('Текст')).toHaveText(long)
  if (!mobile) {
    await cell('Текст').hover()
    await expect(page.getByRole('tooltip')).toHaveText(long)
  }
  await click(cell('Текст'))
  await expect(page.getByRole('textbox')).toHaveValue(long)
  await page.keyboard.press('Escape')
  await edit('Вес', '12,5')
  await expect(cell('Вес')).toHaveText('12,5')
  for (const state of ['да', 'нет', 'да']) {
    await click(cell('Есть'))
    await expect(cell('Есть')).toHaveAccessibleName('Есть, ' + state)
  }
  await click(cell('Момент'))
  await dialog.getByLabel('Дата').fill('2027-01-01')
  await dialog.getByRole('button', { name: 'Сохранить' }).click()
  await expect(dialog.getByRole('alert')).toBeVisible()
  await dialog.getByLabel('Время').fill('01:15')
  await submit('Сохранить')
  await expect(cell('Момент')).toHaveText('сегодня в 01:15')
  await click(cell('Момент'))
  await dialog.getByLabel('Время').fill('01:30')
  await submit('Сохранить')
  await click(cell('Время'))
  await dialog.getByLabel('Время').fill('01:15')
  await submit('Сохранить')
  await click(cell('Дата'))
  await dialog.getByLabel('Дата').fill('2026-12-31')
  await submit('Сохранить')
  await expect(cell('Дата')).toHaveText('вчера')
  expect(Object.values((await data()).rows[0]!.values)).toEqual(
    expect.arrayContaining(['22:15', '2026-12-31', '2026-12-31T22:30:00Z']),
  )
  const middle = table.getByRole('columnheader', { name: /Объём мл/ })
  await expect(middle).toHaveAttribute('draggable', String(!mobile))
  if (mobile) await click(button('Меню колонки Объём мл'))
  else await middle.click({ button: 'right' })
  await page.getByRole('menuitemcheckbox').click()
  await expect(middle).toHaveCSS('position', 'sticky')
  const region = page.getByRole('region', { name: 'Коллекция средств' })
  await region.evaluate((el) => (el.scrollLeft = el.scrollWidth))
  await expect(middle).toBeInViewport()
  await expect(cell('Наименование')).toBeInViewport()
  await region.evaluate((el) => (el.scrollLeft = 0))
  if (!mobile) {
    await middle.dragTo(table.getByRole('columnheader', { name: /Объём упаковки/ }))
    await expect.poll(async () => (await data()).columns[1]?.key).toBe('obem_ml_2')
  }
  for (const action of ['Отмена', 'Удалить']) {
    await menu('Объём мл', 'Удалить колонку')
    await submit(action)
  }
  await expect(cell('Объём мл')).toHaveCount(0)
  await expect(cell(renamed)).toHaveText('75')
  for (const action of ['Отмена', 'Удалить']) {
    await button('Меню строки Крем для рук').click()
    await page.getByRole('menuitem', { name: 'Удалить средство' }).click()
    await submit(action)
  }
  await expect(page.getByText('Пока нет средств')).toBeVisible()
  await expect(button('Меню колонки ' + renamed)).toBeVisible()
  if (mobile) {
    await page.setViewportSize({ width: 375, height: 320 })
    const end = page.getByText(/Добавьте первое средство/)
    await end.scrollIntoViewIfNeeded()
    await expect(end).toBeInViewport({ ratio: 1 })
    await expect(page.getByRole('navigation')).toBeInViewport({ ratio: 1 })
  }
})

test('справочник сохраняет оба режима и согласует значения с настройками', async ({
  page,
}, info) => {
  test.setTimeout(65000)
  const dark = info.project.name === 'mobile'
  await page.emulateMedia({ colorScheme: dark ? 'dark' : 'light' })
  await page.goto('/register')
  for (const [field, value] of Object.entries({
    first_name: 'Анна',
    last_name: 'Волкова',
    email: randomUUID() + '@example.com',
    password: randomUUID(),
  }))
    await page.locator('input[name="' + field + '"]').fill(value)
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const form = page.getByRole('dialog').filter({ has: page.getByRole('heading') })
  const list = page.getByRole('dialog', { name: 'Зона' })
  const cell = page.getByRole('table').getByRole('button', { name: /^Зона, / })
  const save = async (label: string) => {
    await form.getByRole('button', { name: label, exact: true }).click()
    await expect(form).toBeHidden()
  }
  const addOption = async (label: string, index: number) => {
    await form.getByRole('button', { name: 'Добавить вариант' }).click()
    await form.getByRole('textbox', { name: 'Вариант ' + index }).fill(label)
  }
  const choose = (label: string) => list.getByRole('button', { name: label, exact: true }).click()
  const settings = async () => {
    await button('Меню колонки Зона').click()
    await page.getByRole('menuitem', { name: 'Настройки' }).click()
    await expect(form.getByLabel('Тип')).toBeDisabled()
  }
  async function multi(...labels: string[]) {
    await cell.click()
    await expect(list).toBeVisible()
    for (const label of labels) await choose(label)
    await expect(list.getByRole('button', { pressed: true })).toHaveText(['А', 'В'])
    await page.getByRole('heading', { name: /^Косметика/ }).click()
    await expect(list).toBeHidden()
    await expect(cell).toHaveAccessibleName('Зона, А (+1)')
  }

  await button('Создать аккаунт').click()
  await button('Добавить средство').click()
  await form.getByRole('textbox', { name: 'Наименование' }).fill('Крем')
  await save('Создать')
  await button('Добавить колонку').click()
  await form.getByLabel('Название').fill('Зона')
  await form.getByLabel('Тип').selectOption('dictionary')
  await form.getByLabel('Разрешить несколько значений').check()
  for (const [index, label] of ['А', 'Б', 'В'].entries()) await addOption(label, index + 1)
  await save('Создать')
  await expect(cell).toHaveText('Не выбрано')
  await multi('В', 'А')
  await page.reload()
  await expect(cell).toHaveAccessibleName('Зона, А (+1)')
  await cell.click()
  await expect(list.getByRole('button')).toHaveText(['А', 'В', 'Б'])
  await page.keyboard.press('Escape')

  await settings()
  await form.getByRole('button', { name: 'Удалить вариант 3' }).click()
  await expect(form.getByRole('status')).toContainText('будут очищены целиком')
  await save('Сохранить')
  await page.reload()
  await expect(cell).toHaveText('Не выбрано')

  await settings()
  await addOption('В', 3)
  await save('Сохранить')
  await multi('В', 'А')
  await settings()
  await form.getByLabel('Разрешить несколько значений').uncheck()
  await expect(form.getByRole('status')).toContainText('останется первый')
  await save('Сохранить')
  await page.reload()
  await expect(cell).toHaveText('А')
  await cell.click()
  await choose('А')
  await expect(cell).toHaveText('Не выбрано')
  await cell.click()
  await choose('Б')
  await expect(list).toBeHidden()
  await expect(cell).toHaveText('Б')
  await page.reload()
  await expect(cell).toHaveText('Б')

  const api = '/api/cosmetics'
  const readTable = async (): Promise<TableData> => (await page.request.get(api)).json()
  const before = await readTable()
  const dictionary = before.columns.find(({ title }) => title === 'Зона')!
  const row = before.rows[0]!
  const options = dictionary.options!.slice(0, 2)
  const style = { hint: '', align: 'left', bold: false, italic: false, underline: false }
  const settingsUrl = api + '/columns/' + dictionary.uuid
  const setOptions = (values: typeof options) =>
    page.request.post(settingsUrl, {
      data: {
        title: dictionary.title,
        type: 'dictionary',
        editable: true,
        header: style,
        cell: style,
        fill: null,
        multiple: true,
        options: values,
      },
    })
  const saveChoices = () =>
    page.request.post(row.endpoints[dictionary.key]!, {
      data: { [dictionary.key]: options.map(({ uuid }) => uuid) },
    })
  expect(options).toHaveLength(2)
  expect((await setOptions(options)).status()).toBe(204)
  expect((await saveChoices()).status()).toBe(204)
  const [edit, remove] = await Promise.all([saveChoices(), setOptions(options.slice(0, 1))])
  expect([204, 400]).toContain(edit.status())
  expect(remove.status()).toBe(204)
  const after = await readTable()
  expect(after.columns.find(({ uuid }) => uuid === dictionary.uuid)?.options).toEqual(
    options.slice(0, 1),
  )
  expect(after.rows[0]?.values[dictionary.key]).toBeNull()
  const removed = await saveChoices()
  expect(removed.status()).toBe(400)
  expect(await removed.json()).toEqual({ detail: expect.any(String) })
  expect((await readTable()).rows[0]?.values[dictionary.key]).toBeNull()
})
