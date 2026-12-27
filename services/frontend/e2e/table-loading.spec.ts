import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

test('ожидание блокирует правки, оставляет поиск доступным и сохраняет выдачу при ошибке', async ({
  page,
}, info) => {
  const mobile = info.project.name === 'mobile'
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const table = page.getByRole('table')
  const search = page.getByRole('searchbox')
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
  expect(
    (await page.request.post('/api/cosmetics/rows', { data: { name: 'КРЕМ' } })).status(),
  ).toBe(204)
  await page.reload()
  const cell = button('Наименование, КРЕМ')
  await expect(cell).toBeEnabled()

  let releaseSearch = () => {}
  const waiting = new Promise<void>((resolve) => {
    releaseSearch = resolve
  })
  await page.route('**/api/cosmetics/query?*', async (route) => {
    await waiting
    await route.continue()
  })
  try {
    await search.fill('[')
    await expect(table).toHaveAttribute('aria-busy', 'true')
    await expect(table).toHaveClass(/opacity-55/)
    await expect(page.getByText('Загрузка средств…', { exact: true })).toBeVisible()
    await expect(cell).toBeDisabled()
    const menu = button('Меню строки КРЕМ')
    await expect(menu).toBeDisabled()
    await cell.press('Enter')
    await menu.press('Space')
    if (mobile) {
      await cell.tap({ force: true })
      await menu.tap({ force: true })
    } else {
      await cell.click({ force: true })
      await menu.click({ force: true })
    }
    await expect(page.getByRole('textbox', { name: 'Наименование', exact: true })).toHaveCount(0)
    await expect(page.getByRole('menu')).toHaveCount(0)
    await button('Фильтрация').click()
    await expect(page.getByRole('dialog', { name: 'Фильтрация' })).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(search).toBeEnabled()
    await expect(button('Сбросить фильтры и сортировку')).toBeEnabled()
  } finally {
    releaseSearch()
  }
  await expect(page.getByRole('alert')).toContainText('Некорректное регулярное выражение')
  await expect(cell).toBeEnabled()
  await button('Сбросить фильтры и сортировку').click()
  await expect(page.getByRole('alert')).toHaveCount(0)

  let releaseSave = () => {}
  const saving = new Promise<void>((resolve) => {
    releaseSave = resolve
  })
  await page.route('**/api/cosmetics/rows?*', async (route) => {
    await saving
    await route.continue()
  })
  await button('Добавить средство').click()
  const dialog = page.getByRole('dialog', { name: 'Новое средство' })
  await dialog.getByLabel('Наименование').fill('Тоник')
  try {
    await dialog.getByRole('button', { name: 'Создать' }).click()
    await expect(page.getByText('Сохранение…', { exact: true }).first()).toBeVisible()
    await expect(table).toHaveAttribute('aria-busy', 'true')
    await expect(dialog.getByLabel('Наименование')).toBeDisabled()
    await search.fill('^крем')
  } finally {
    releaseSave()
  }
  await expect(dialog).toBeHidden()
  await expect(table).toHaveAttribute('aria-busy', 'false')
  await expect(search).toHaveValue('^крем')
  await expect(page.getByText('Итоги по фильтру')).toBeVisible()
  await expect(cell).toBeEnabled()
  await expect(button('Наименование, Тоник')).toHaveCount(0)
})
