import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

test('интеграции: выпуск, перевыпуск, отзыв и защита токена', async ({ page, context }, info) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  const logs: string[] = []
  page.on('console', (message) => logs.push(message.text()))
  await page.goto('/register')
  await page.locator('input[name="first_name"]').fill('Анна')
  await page.locator('input[name="last_name"]').fill('Миронова')
  await page.locator('input[name="email"]').fill(randomUUID() + '@example.com')
  await page.locator('input[name="password"]').fill(randomUUID())
  await page.getByRole('button', { name: 'Создать аккаунт', exact: true }).click()
  await expect(page).toHaveURL(/\/cosmetics\?workspace=[\da-f-]{36}$/)
  const workspace = new URL(page.url()).searchParams.get('workspace')

  await page.getByRole('link', { name: /Профиль,/ }).click()
  await page.getByRole('link', { name: 'Интеграции', exact: true }).click()
  await expect(page).toHaveURL(new RegExp('/integrations\\?workspace=' + workspace + '$'))
  const create = page.getByRole('button', { name: 'Создать токен' })
  await expect(create).toBeVisible()
  await create.click()
  const token = page.getByRole('textbox', { name: 'Токен' })
  const first = await token.inputValue()
  expect(first).toMatch(/^pl_/)
  const link = page.getByRole('textbox', { name: 'Ссылка подключения' })
  await expect(link).toHaveValue(new RegExp('/t/' + first + '/mcp$'))
  await expect(page.getByText(/больше не покажется/)).toBeVisible()
  await page.getByRole('button', { name: 'Копировать: Токен' }).click()
  await expect(page.getByRole('button', { name: 'Копировать: Токен' })).toContainText('Скопировано')
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(first)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  if (process.env.E2E_SCREENSHOTS)
    await page.screenshot({ path: info.outputPath('integrations-issued.png'), fullPage: true })

  await page.reload()
  await expect(page.getByRole('button', { name: 'Перевыпустить' })).toBeVisible()
  await expect(page.getByText('pl_••••••••')).toBeVisible()
  await expect(page.locator('body')).not.toContainText(first)

  await page.getByRole('button', { name: 'Перевыпустить' }).click()
  await page.getByRole('button', { name: 'Отмена' }).click()
  await expect(page.getByRole('textbox', { name: 'Токен' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Перевыпустить' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Перевыпустить' }).click()
  const second = await token.inputValue()
  expect(second).not.toBe(first)
  await page.getByRole('button', { name: 'Закрыть' }).click()
  await expect(page.locator('body')).not.toContainText(second)

  await page.emulateMedia({ colorScheme: 'dark' })
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  if (process.env.E2E_SCREENSHOTS)
    await page.screenshot({ path: info.outputPath('integrations-dark.png'), fullPage: true })

  await page.getByRole('button', { name: 'Отозвать' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Отозвать' }).click()
  await expect(create).toBeVisible()

  const storage = await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))
  for (const value of [first, second]) {
    expect(storage).not.toContain(value)
    expect(page.url()).not.toContain(value)
    expect(logs.join('\n')).not.toContain(value)
  }
})

test('интеграции без сессии ведут ко входу', async ({ page }) => {
  await page.goto('/integrations')
  await expect(page).toHaveURL(/\/login$/)
})
