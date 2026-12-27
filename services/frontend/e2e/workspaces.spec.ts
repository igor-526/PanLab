import { randomUUID } from 'node:crypto'
import { expect, test, type Page } from '@playwright/test'

const api = '/api/workspaces'
const table = '/api/cosmetics'
const names = (page: Page) => page.getByRole('combobox', { name: 'Воркспейс', exact: true })
const manage = (page: Page) => names(page).selectOption({ label: 'Управление воркспейсами' })
const manager = (page: Page) => page.getByRole('dialog', { name: 'Воркспейсы' })
const selected = (page: Page) => new URL(page.url()).searchParams.get('workspace')

async function register(page: Page) {
  await page.goto('/register')
  const credentials = { email: randomUUID() + '@example.com', password: randomUUID() }
  for (const [field, value] of Object.entries({
    first_name: 'Анна',
    last_name: 'Волкова',
    ...credentials,
  }))
    await page.locator('input[name="' + field + '"]').fill(value)
  await page.getByRole('button', { name: 'Создать аккаунт' }).click()
  await expect(page.getByText('Пока нет средств')).toBeVisible()
  return credentials
}

test('вкладки сохраняют выбранную таблицу, основное пространство и база знаний общие', async ({
  page,
  context,
  browser,
}) => {
  test.skip(test.info().project.name === 'mobile', 'На телефоне селектор проверяется в профиле')
  const credentials = await register(page)
  const first = selected(page)!
  await manage(page)
  await expect(manager(page).getByRole('button', { name: 'Удалить' })).toBeDisabled()
  await expect(manager(page).getByText('Последний воркспейс удалить нельзя.')).toBeVisible()
  await manager(page).getByRole('button', { name: 'Создать воркспейс' }).click()
  await manager(page).getByLabel('Название').fill('Работа')
  await manager(page).getByRole('button', { name: 'Создать', exact: true }).click()
  await expect(manager(page)).toBeHidden()
  await expect(names(page).locator('option:checked')).toHaveText('Работа')
  const second = selected(page)!
  expect(second).not.toBe(first)
  await expect(page.getByText('Пока нет средств')).toBeVisible()

  await manage(page)
  const work = manager(page).getByRole('listitem').filter({ hasText: 'Работа' })
  await work.getByRole('button', { name: 'Переименовать' }).click()
  await manager(page).getByLabel('Название').fill('Поездки')
  await manager(page).getByRole('button', { name: 'Сохранить' }).click()
  await manager(page).getByRole('button', { name: 'Готово' }).click()
  await expect(names(page).locator('option:checked')).toHaveText('Поездки')

  const writing = await context.newPage()
  await writing.goto('/cosmetics?workspace=' + first)
  expect(
    (
      await writing.request.post(table + '/rows?workspace_uuid=' + first, {
        data: { name: 'Крем' },
      })
    ).status(),
  ).toBe(204)
  await writing.reload()
  await writing.getByRole('button', { name: 'Наименование, Крем' }).click()
  const input = writing.getByRole('textbox', { name: 'Наименование' })
  await input.fill('Крем для рук')
  await names(writing).selectOption(second)
  await expect(writing.getByRole('alert')).toContainText('Сохраните или отмените правки')
  await expect(input).toHaveValue('Крем для рук')
  expect(selected(writing)).toBe(first)
  await writing.getByRole('button', { name: 'Отменить переход' }).click()
  await expect(input).toHaveValue('Крем для рук')
  await manage(writing)
  await expect(writing.getByRole('alert')).toContainText('Сохраните или отмените правки')
  await expect(manager(writing)).toBeHidden()
  await expect(input).toHaveValue('Крем для рук')
  await writing.getByRole('button', { name: 'Отменить переход' }).click()

  let releaseSave = () => {}
  const ready = new Promise<void>((resolve) => {
    releaseSave = resolve
  })
  let seen = ''
  await writing.route('**/api/cosmetics/rows/**', async (route) => {
    seen = new URL(route.request().url()).searchParams.get('workspace_uuid') ?? ''
    await ready
    await route.continue()
  })
  await input.press('Enter')
  await expect.poll(() => seen).toBe(first)
  await manage(writing)
  await expect(writing.getByRole('alert')).toContainText('Дождитесь завершения сохранения')
  await expect(manager(writing)).toBeHidden()
  await writing.getByRole('button', { name: 'Отменить переход' }).click()

  await manage(page)
  await manager(page)
    .getByRole('listitem')
    .filter({ hasText: 'Поездки' })
    .getByRole('button', { name: 'Сделать основным' })
    .click()
  await expect(manager(page).getByText('Поездки (основной)')).toBeVisible()
  await manager(page).getByRole('button', { name: 'Готово' }).click()
  releaseSave()
  await expect(writing.getByRole('button', { name: 'Наименование, Крем для рук' })).toBeVisible()
  expect(selected(page)).toBe(second)
  expect(selected(writing)).toBe(first)
  await expect(page.getByText('Пока нет средств')).toBeVisible()

  const returning = await browser.newPage({ baseURL: new URL(page.url()).origin })
  try {
    await returning.goto('/login')
    for (const [field, value] of Object.entries(credentials))
      await returning.locator('input[name="' + field + '"]').fill(value)
    await returning.getByRole('button', { name: 'Войти' }).click()
    await expect(names(returning).locator('option:checked')).toHaveText('Поездки (основной)')
    expect(selected(returning)).toBe(second)
  } finally {
    await returning.close()
  }

  const loading = await context.newPage()
  const matchesTable = (url: URL) => url.pathname === table
  let releaseFirst = () => {}
  const firstBlocked = new Promise<void>((resolve) => {
    releaseFirst = resolve
  })
  let releaseSecond = () => {}
  const secondBlocked = new Promise<void>((resolve) => {
    releaseSecond = resolve
  })
  await loading.route(matchesTable, async (route) => {
    const target = new URL(route.request().url()).searchParams.get('workspace_uuid')
    await (target === first ? firstBlocked : secondBlocked)
    await route.continue()
  })
  try {
    const firstRequested = loading.waitForRequest((request) => matchesTable(new URL(request.url())))
    await loading.goto('/cosmetics?workspace=' + first)
    await firstRequested
    await names(loading).selectOption(second)
    const firstResponse = loading.waitForResponse((response) => {
      const url = new URL(response.url())
      return matchesTable(url) && url.searchParams.get('workspace_uuid') === first
    })
    releaseFirst()
    expect((await firstResponse).status()).toBe(200)
    await expect(loading.getByText('Крем для рук')).toHaveCount(0)
    releaseSecond()
    await expect(loading.getByText('Пока нет средств')).toBeVisible()
    await expect(loading.getByText('Крем для рук')).toHaveCount(0)
  } finally {
    releaseFirst()
    releaseSecond()
    await loading.close()
  }

  const article = await page.request.post('/api/knowledge/articles', {
    data: { name: 'Заметка', parent_uuid: null },
  })
  expect(article.status()).toBe(200)
  const { uuid } = await article.json()
  const articleUrl = '/knowledge?article=' + uuid
  expect(
    (
      await page.request.post('/api/knowledge/articles/' + uuid, {
        data: { markdown: 'Общий текст статьи' },
      })
    ).status(),
  ).toBe(204)
  await writing.goto(articleUrl)
  await expect(writing.getByRole('heading', { name: 'Заметка' })).toBeVisible()
  await expect(writing.getByText('Общий текст статьи')).toBeVisible()
  await names(writing).selectOption(second)
  await expect.poll(() => selected(writing)).toBe(second)
  expect(new URL(writing.url()).searchParams.get('article')).toBe(uuid)
  await expect(writing.getByRole('heading', { name: 'Заметка' })).toBeVisible()
  await writing.getByRole('link', { name: 'Косметика' }).click()
  await expect(writing.getByText('Пока нет средств')).toBeVisible()
  await expect(writing.getByRole('searchbox')).toHaveValue('')
  await writing.goto(articleUrl)
  const stale = await context.newPage()
  await stale.goto('/cosmetics?workspace=' + second)
  await expect(stale.getByText('Пока нет средств')).toBeVisible()

  await manage(page)
  await manager(page)
    .getByRole('listitem')
    .filter({ hasText: 'Поездки' })
    .getByRole('button', { name: 'Удалить' })
    .click()
  await expect(
    manager(page).getByText('Таблица косметики, её колонки и значения будут удалены.'),
  ).toBeVisible()
  await manager(page).getByRole('button', { name: 'Удалить', exact: true }).click()
  await expect(manager(page).getByRole('alert')).toContainText('Выберите новый основной')
  await manager(page).getByLabel('Новый основной').selectOption(first)
  await manager(page).getByRole('button', { name: 'Удалить', exact: true }).click()
  await manager(page).getByRole('button', { name: 'Готово' }).click()
  await stale.reload()
  await expect(stale.getByRole('alert')).toContainText('Воркспейс недоступен')
  await stale.getByRole('button', { name: 'Открыть основной' }).click()
  await expect(stale.getByRole('button', { name: 'Наименование, Крем для рук' })).toBeVisible()
  await expect(writing).toHaveURL(new RegExp(articleUrl.replace('?', '\\?') + '$'))
  await expect(writing.getByRole('heading', { name: 'Заметка' })).toBeVisible()
  await page.goto(articleUrl)
  await expect(page.getByText('Общий текст статьи')).toBeVisible()
})

test('параллельные удаления и назначение оставляют один основной', async ({ page }) => {
  await register(page)
  const first = selected(page)!
  for (let attempt = 0; attempt < 3; attempt++) {
    const created = await page.request.post(api, { data: { name: 'Конкурентный' } })
    expect(created.status()).toBe(200)
    const { uuid: second } = await created.json()
    const responses = await Promise.all([
      page.request.delete(api + '/' + first + '?replacement_uuid=' + second),
      page.request.delete(api + '/' + second + '?replacement_uuid=' + first),
      page.request.post(api + '/' + second + '/primary'),
    ])
    expect(
      responses
        .slice(0, 2)
        .map((response) => response.status())
        .sort(),
    ).toEqual([204, 400])
    expect([204, 400]).toContain(responses[2]!.status())
    const { workspaces } = await (await page.request.get(api)).json()
    expect(workspaces).toHaveLength(1)
    expect(workspaces[0]?.is_primary).toBe(true)
    if (workspaces[0].uuid !== first) break
  }
})

test('мобильный профиль выбирает воркспейс для следующего открытия таблицы', async ({ page }) => {
  test.skip(test.info().project.name !== 'mobile', 'Мобильная навигация')
  await register(page)
  const first = selected(page)
  expect(first).toBeTruthy()
  const response = await page.request.post(api, { data: { name: 'Телефон' } })
  expect(response.status()).toBe(200)
  const { uuid: second } = await response.json()
  expect(await names(page).count()).toBe(0)
  await page.getByRole('searchbox').fill('^крем')
  await page.getByRole('link', { name: /^Профиль/ }).tap()
  await expect(page.getByRole('heading', { name: 'Воркспейсы' })).toBeVisible()
  await manage(page)
  await expect(manager(page)).toBeVisible()
  expect(selected(page)).toBe(first)
  await manager(page).getByRole('button', { name: 'Готово' }).tap()
  await names(page).selectOption(second)
  await expect(page.getByRole('heading', { name: 'Профиль' })).toBeVisible()
  await expect.poll(() => selected(page)).toBe(second)
  await page.getByRole('link', { name: 'Косметика' }).tap()
  await expect(page.getByText('Пока нет средств')).toBeVisible()
  await expect(page.getByRole('searchbox')).toHaveValue('')
  expect(selected(page)).toBe(second)
})
