import { randomUUID } from 'node:crypto'
import { expect, test, type Locator } from '@playwright/test'

test('дерево, перенос и правка Markdown в обеих темах', async ({ page }, info) => {
  const mobile = info.project.name === 'mobile'
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  const dialog = page.getByRole('dialog')
  const create = async (kind: string, name: string, parent?: string) => {
    await button(kind).click()
    await dialog.getByLabel('Название').fill(name)
    if (parent) await dialog.getByLabel('Расположение').selectOption({ label: parent })
    await dialog.getByRole('button', { name: 'Создать' }).click()
    await expect(dialog).toBeHidden()
  }
  const tree = async () => {
    if (mobile) {
      await button('К дереву').click()
      await expect(page.getByRole('complementary')).toBeVisible()
    }
  }
  const snapshot = async (name: string) => {
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    if (process.env.E2E_SCREENSHOTS)
      await page.screenshot({
        path: info.outputPath(name + '.png'),
        animations: 'disabled',
        fullPage: true,
      })
  }
  await page.goto('/register')
  for (const [field, value] of Object.entries({
    first_name: 'Анна',
    last_name: 'Волкова',
    email: randomUUID() + '@example.com',
    password: randomUUID(),
  }))
    await page.locator('input[name="' + field + '"]').fill(value)
  await button('Создать аккаунт').click()
  await page.getByRole('link', { name: 'База знаний' }).click()
  const panels = async (panel: Locator, editing = false) => {
    if (mobile) return
    const viewport = page.viewportSize()!
    for (const height of [1440, viewport.height]) {
      await page.setViewportSize({ ...viewport, height })
      for (const element of [page.getByRole('complementary'), panel]) {
        expect(await element.evaluate((el) => el.getBoundingClientRect().bottom)).toBe(height - 32)
      }
      if (editing)
        expect(
          await page.locator('.ProseMirror').evaluate((el) => el.getBoundingClientRect().bottom),
        ).toBe(height - 33)
    }
  }
  await panels(page.locator('main section'))
  await create('Новая папка', 'Уход')
  await create('Новая папка', 'Составы', 'Уход')
  await create('Новая статья', 'Крем')
  await expect(button('Редактировать')).toBeVisible()
  await button('Редактировать').click()
  await panels(page.getByRole('article'), true)
  await page.locator('.top-bar-heading-button').click()
  await button('Заголовок 2').click()
  await page.locator('.ProseMirror[contenteditable=true]').click()
  await page.keyboard.insertText('Заметка')
  await button('Сохранить').click()
  await expect(page.locator('.ProseMirror h2')).toHaveText('Заметка')
  await expect(page.getByRole('link', { name: 'База знаний' })).toHaveAttribute(
    'aria-current',
    'page',
  )
  await panels(page.getByRole('article'))
  await tree()
  await create('Новая статья', 'Тоник')
  await expect(button('Редактировать')).toBeVisible()
  const path = '/api/knowledge/articles/' + new URL(page.url()).searchParams.get('article')
  const markdown = [
    '## Применение',
    '',
    '- Утром',
    '- Вечером',
    '',
    '[Подробнее](https://example.org/)',
    '',
    '| Компонент | Доля |',
    '| --- | --- |',
    '| Вода | 50% |',
    '',
    '```js',
    'const count = 1',
    '```',
    '',
    '[Не открывать](javascript:alert(1))',
    '',
    '<script>document.body.remove()</script>',
    '',
  ].join('\n')
  expect((await page.request.post(path, { data: { markdown } })).status()).toBe(204)
  await page.reload()
  const viewer = page.locator('.ProseMirror')
  await expect(viewer.locator('h2')).toHaveText('Применение')
  await button('Редактировать').click()
  const editor = page.locator('.ProseMirror[contenteditable=true]')
  await editor.locator('h2').click()
  await page.keyboard.press('End')
  await page.keyboard.insertText(' тоника')
  await expect(button('Сохранить')).toBeEnabled()
  page.once('dialog', (d) => d.dismiss())
  await (mobile ? button('К дереву') : button('Крем')).click()
  await expect(editor.locator('h2')).toHaveText('Применение тоника')
  page.once('dialog', (d) => d.dismiss())
  await page.getByRole('link', { name: 'Косметика' }).click()
  await expect(editor.locator('h2')).toHaveText('Применение тоника')
  await snapshot('editor')
  await button('Сохранить').click()
  await expect(button('Редактировать')).toBeVisible()
  await page.reload()
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    await expect(page.locator('html')).toHaveAttribute('data-theme', colorScheme)
    await expect(viewer.locator('h2')).toHaveText('Применение тоника')
    await expect(viewer.locator('li')).toHaveCount(2)
    await expect(viewer.getByText('Подробнее')).toHaveAttribute('href', 'https://example.org/')
    await expect(viewer.getByRole('table')).toContainText('Вода')
    await expect(viewer.locator('pre')).toContainText('const count = 1')
    await expect(viewer.locator('script,a[href^="javascript:"]')).toHaveCount(0)
    await snapshot('article-' + colorScheme)
  }
  await tree()
  for (const name of ['Крем', 'Тоник']) await page.getByLabel('Выбрать ' + name).check()
  await button('Переместить').click()
  await dialog.getByLabel('Расположение').selectOption({ label: 'Уход / Составы' })
  await dialog.getByRole('button', { name: 'Переместить' }).click()
  await expect(dialog).toBeHidden()
  await page.reload()
  for (const name of ['Крем', 'Тоник'])
    await expect(page.getByTitle('Уход / Составы / ' + name)).toBeVisible()
  await snapshot('tree')
  await page.getByLabel('Выбрать Крем').check()
  await button('Переименовать').click()
  await dialog.getByLabel('Название').fill('Эмульсия')
  await dialog.getByRole('button', { name: 'Сохранить' }).click()
  await page.getByLabel('Выбрать Эмульсия').check()
  await button('Удалить').click()
  await dialog.getByRole('button', { name: 'Удалить' }).click()
  await expect(button('Эмульсия')).toHaveCount(0)
  await expect(button('Тоник')).toBeVisible()

  const last = 'Последний абзац'
  expect(
    (
      await page.request.post(path, { data: { markdown: 'Текст статьи\n\n'.repeat(70) + last } })
    ).status(),
  ).toBe(204)
  for (let i = 0; i < 16; i++) {
    const result = await page.request.post('/api/knowledge/folders', {
      data: { name: 'Папка ' + i, parent_uuid: null },
    })
    expect(result.status()).toBe(200)
  }
  await page.setViewportSize({ width: mobile ? 375 : 768, height: 500 })
  await page.goto('/knowledge')
  await button('Тоник').scrollIntoViewIfNeeded()
  await expect(button('Тоник')).toBeInViewport({ ratio: 1 })
  await button('Тоник').click()
  const end = viewer.getByText(last)
  await end.scrollIntoViewIfNeeded()
  await expect(end).toBeInViewport({ ratio: 1 })
  if (!mobile) {
    await expect(button('Тоник')).toBeInViewport({ ratio: 1 })
    await expect(button('Редактировать')).toBeInViewport({ ratio: 1 })
  }
  await button('Редактировать').click()
  await editor.getByText(last).click()
  await page.keyboard.press('End')
  await page.keyboard.insertText('!')
  await button('Сохранить').click()
  await expect(viewer.getByText(last + '!')).toBeVisible()
  await tree()
})
