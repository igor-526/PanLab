import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

test('прямой переход при отключённой регистрации', async ({ page }) => {
  await page.route('**/api/auth/settings', (route) =>
    route.fulfill({ json: { registration_enabled: false } }),
  )
  await page.goto('/register')
  await expect(page.getByRole('button', { name: 'Войти' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Создать аккаунт' })).toHaveCount(0)
})

test('установка и статический кэш', async ({ page }) => {
  await page.goto('/login')
  await expect(page.locator('link[rel="manifest"]')).toHaveAttribute(
    'href',
    '/manifest.webmanifest',
  )
  const manifest = await (await page.request.get('/manifest.webmanifest')).json()
  expect(manifest).toMatchObject({ name: 'PanLab', display: 'standalone', start_url: '/' })
  for (const size of [192, 512]) {
    const path = manifest.icons.find(
      (icon: { sizes: string }) => icon.sizes === size + 'x' + size,
    )?.src
    expect(path).toBeTruthy()
    await expect(async () => {
      const pixels = await page.evaluate(async (src) => {
        const image = new Image()
        image.src = src
        await image.decode()
        return [image.naturalWidth, image.naturalHeight]
      }, path)
      expect(pixels).toEqual([size, size])
    }).toPass({ timeout: 3000 })
  }
  const cached = await page.evaluate(async () => {
    await navigator.serviceWorker.ready
    const urls = await Promise.all(
      (await caches.keys()).map(async (key) =>
        (await (await caches.open(key)).keys()).map((request) => new URL(request.url).pathname),
      ),
    )
    return urls.flat()
  })
  expect(cached).toContain('/index.html')
  expect(cached.some((path) => path.startsWith('/api/'))).toBe(false)
})

test('регистрация, профиль, настройки, восстановление и выход', async ({ page, context }, info) => {
  const address = randomUUID() + '@example.com'
  const password = randomUUID()
  const newPassword = randomUUID()
  const input = (name: string) => page.locator('input[name="' + name + '"]')
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  async function snapshot(name: string) {
    await page.evaluate(() => document.fonts.ready.then(() => true))
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    if (process.env.E2E_SCREENSHOTS)
      await page.screenshot({
        path: info.outputPath(name + '.png'),
        fullPage: true,
        animations: 'disabled',
      })
  }

  await page.goto('/')
  await expect(page).toHaveURL(/\/login$/)
  await expect(button('Зарегистрироваться')).toBeVisible()
  await snapshot('login')
  await button('Зарегистрироваться').click()
  await input('first_name').fill('Анна')
  await input('last_name').fill('Миронова')
  await input('email').fill(address)
  await input('password').fill(password)
  await button('Создать аккаунт').click()
  await expect(page).toHaveURL(/\/cosmetics\?workspace=[\da-f-]{36}$/)
  await expect(page.getByRole('button', { name: 'Добавить средство' })).toBeVisible()
  await snapshot('cosmetics')
  const profile = page.getByRole('link', { name: /Профиль,/ })
  const nav = page.getByRole('navigation', { name: 'Основная навигация' })
  const cosmetics = nav.getByRole('link', { name: 'Косметика' })
  const knowledge = nav.getByRole('link', { name: 'База знаний' })
  await expect(cosmetics).toHaveAttribute('aria-current', 'page')
  await expect(profile).toHaveAccessibleName('Профиль, Анна Миронова')
  const viewport = page.viewportSize()!
  for (const width of [768, 767, viewport.width]) {
    await page.setViewportSize({ width, height: viewport.height })
    const mobile = width < 768
    await expect(nav.getByRole('link')).toHaveCount(mobile ? 3 : 4)
    await expect(nav.getByRole('link', { name: 'PanLab' })).toHaveCount(mobile ? 0 : 1)
    const bounds = await nav.boundingBox()
    expect(mobile ? bounds!.y + bounds!.height : bounds!.y).toBe(mobile ? viewport.height : 0)
    for (const link of [cosmetics, knowledge, profile]) {
      await expect(link.locator('svg')).toHaveCount(1)
      if (mobile) await expect(link.locator('svg')).toBeVisible()
    }
  }
  await knowledge.focus()
  await page.keyboard.press('Tab')
  if (viewport.width >= 768) {
    await expect(nav.getByRole('combobox', { name: 'Воркспейс' })).toBeFocused()
    await page.keyboard.press('Tab')
  }
  await expect(profile).toBeFocused()
  await expect(profile).toHaveCSS('outline-style', 'solid')
  const workspace = new URL(page.url()).searchParams.get('workspace')
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(new RegExp('/profile\\?workspace=' + workspace + '$'))
  await expect(input('email')).toHaveValue(address)
  await expect(profile).toHaveAttribute('aria-current', 'page')
  await snapshot('profile')
  if (info.project.name === 'mobile') {
    await button('Выйти').scrollIntoViewIfNeeded()
    await expect(button('Выйти')).toBeInViewport({ ratio: 1 })
    const bounds = (await nav.boundingBox())!
    expect(bounds.y + bounds.height).toBe(viewport.height)
    expect(
      await button('Выйти').evaluate((el) => el.getBoundingClientRect().bottom),
    ).toBeLessThanOrEqual(bounds.y)
  }
  await page.emulateMedia({ colorScheme: 'dark' })
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await snapshot('profile-dark')
  await page.getByRole('radio', { name: 'Светлая' }).click()
  await context.clearCookies({ name: 'access_token' })
  const refresh = page.waitForResponse((response) => response.url().endsWith('/api/auth/refresh'))
  await page.reload()
  expect((await refresh).status()).toBe(204)
  await expect(input('email')).toHaveValue(address)
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')

  const save = button('Сохранить изменения')
  await input('first_name').fill('Мария')
  await input('middle_name').fill('Ивановна')
  await save.click()
  await expect(profile).toHaveAccessibleName(/Мария/)
  await input('middle_name').clear()
  const nextAddress = randomUUID() + '@example.com'
  await input('email').fill(nextAddress)
  const confirm = page.getByLabel('Текущий пароль для смены почты')
  await confirm.fill(randomUUID())
  await save.click()
  await expect(page.getByRole('alert')).toContainText('Неверный текущий пароль')
  await confirm.fill(password)
  await save.click()
  await expect(confirm).toHaveCount(0)
  await input('current_password').fill(password)
  await input('new_password').fill(newPassword)
  await button('Изменить пароль').click()
  await expect(page.getByText('Пароль изменён')).toBeVisible()
  await page.reload()
  await expect(input('email')).toHaveValue(nextAddress)
  await expect(input('middle_name')).toHaveValue('')
  await button('Выйти').click()
  await expect(page).toHaveURL(/\/login$/)
  await page.goBack()
  await expect(button('Войти')).toBeVisible()
  await expect(profile).toHaveCount(0)

  await input('email').fill(nextAddress)
  await input('password').fill(newPassword)
  await button('Войти').click()
  await expect(profile).toHaveAccessibleName(/Мария/)
  await profile.click()
  await button('Выйти').click()
  await expect(page).toHaveURL(/\/login$/)
})
