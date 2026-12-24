import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { http, HttpResponse, delay } from 'msw'
import { expect, it, vi } from 'vitest'
import { AuthPage } from '@/features/auth'
import { loadSession, withSession, login } from '@/features/auth/services/auth'
import { ProfilePage } from '@/features/profile'
import {
  RouterProvider,
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
} from '@tanstack/react-router'
import { server } from './setup'

const api = 'http://localhost/api/auth'
const profile = {
  uuid: 'a4384024-5e6a-44bf-88bb-46a30333faa5',
  workspace_uuid: '4776e9f8-a391-45bc-a7c4-eab3942c09bb',
  first_name: 'Анна',
  last_name: 'Котова',
  middle_name: 'Петровна',
  email: 'ann@example.org',
  created_at: '2026-10-02T11:03:09Z',
}
const unauthorized = () => HttpResponse.json({ detail: 'Нет доступа' }, { status: 401 })
const empty = () => new HttpResponse(null, { status: 204 })

it('не принимает некорректные и пустые ответы профиля', async () => {
  for (const response of [HttpResponse.json({ first_name: 'Анна' }), empty()]) {
    server.use(http.get(api + '/me', () => response))
    await expect(loadSession()).rejects.toThrow('неожиданный ответ')
  }
})

it('возвращает ошибку входа без обновления сессии', async () => {
  server.use(http.post(api + '/login', unauthorized))
  await expect(login({ email: profile.email, password: 'test' })).rejects.toThrow('Нет доступа')
})

it('объединяет одновременные обновления сессии', async () => {
  let ready = false
  const refresh = vi.fn(async () => {
    await delay(20)
    ready = true
    return empty()
  })
  server.use(
    http.get(api + '/me', () => (ready ? HttpResponse.json(profile) : unauthorized())),
    http.post(api + '/refresh', refresh),
  )
  expect(await Promise.all([loadSession(), loadSession()])).toEqual([profile, profile])
  expect(refresh).toHaveBeenCalledTimes(1)
})

it('завершает восстановление после одной попытки', async () => {
  const refresh = vi.fn(empty)
  server.use(http.get(api + '/me', unauthorized), http.post(api + '/refresh', refresh))
  expect(await loadSession()).toBeNull()
  expect(refresh).toHaveBeenCalledTimes(1)
})

it('закрывает доступ к профилю при истечении обеих cookies', async () => {
  const expire = vi.fn()
  server.use(
    http.post(api + '/login', unauthorized),
    http.get(api + '/me', unauthorized),
    http.post(api + '/refresh', unauthorized),
  )
  await expect(
    withSession(() => login({ email: 'a@b.ru', password: 'test' }), expire),
  ).rejects.toThrow('Нет доступа')
  expect(expire).toHaveBeenCalledOnce()
})

it('при прямом переходе на регистрацию ждёт настройки и оставляет только вход при запрете', async () => {
  server.use(http.get(api + '/settings', () => HttpResponse.json({ registration_enabled: false })))
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AuthPage registering onSwitch={vi.fn()} />
    </QueryClientProvider>,
  )
  expect(screen.getByRole('status')).toHaveTextContent('Загрузка')
  expect(await screen.findByRole('button', { name: 'Войти' })).toBeEnabled()
  expect(screen.queryByText('Зарегистрироваться')).not.toBeInTheDocument()
})

async function renderProfile() {
  const client = new QueryClient()
  client.setQueryData(['session'], profile)
  const root = createRootRoute({ component: ProfilePage })
  const router = createRouter({
    routeTree: root.addChildren([createRoute({ getParentRoute: () => root, path: '/' })]),
    history: createMemoryHistory({ initialEntries: ['/'] }),
  })
  await router.load()
  render(
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
  return client
}

it('сохраняет только изменённые поля и очищает отчество через null', async () => {
  let body: unknown
  const updated = { ...profile, middle_name: null }
  server.use(
    http.post(api + '/me', async ({ request }) => {
      body = await request.json()
      return HttpResponse.json(updated)
    }),
  )
  const client = await renderProfile()
  const user = userEvent.setup()
  await user.clear(screen.getByLabelText('Отчество'))
  await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
  expect(await screen.findByText('Изменения сохранены')).toBeVisible()
  expect(body).toEqual({ middle_name: null })
  expect(client.getQueryData(['session'])).toEqual(updated)
})

it('сохраняет сессию при неверном пароле, очищает поля после 204', async () => {
  const client = await renderProfile()
  const user = userEvent.setup()
  server.use(
    http.post(api + '/change-password', unauthorized),
    http.get(api + '/me', () => HttpResponse.json(profile)),
  )
  await user.type(screen.getByLabelText('Текущий пароль'), 'test-1234')
  await user.type(screen.getByLabelText('Новый пароль'), 'new-test-1234')
  const save = screen.getByRole('button', { name: 'Изменить пароль' })
  await user.click(save)
  expect(await screen.findByRole('alert')).toHaveTextContent('Нет доступа')
  expect(client.getQueryData(['session'])).toEqual(profile)
  server.use(http.post(api + '/change-password', empty))
  await user.click(save)
  expect(await screen.findByText('Пароль изменён')).toBeVisible()
  expect(screen.getByLabelText('Новый пароль')).toHaveValue('')
})

it('после выхода очищает профиль и кэш запросов', async () => {
  const client = await renderProfile()
  client.setQueryData(['private'], 'данные')
  server.use(http.post(api + '/logout', empty))
  await userEvent.click(screen.getByRole('button', { name: 'Выйти' }))
  expect(client.getQueryData(['session'])).toBeNull()
  expect(client.getQueryData(['private'])).toBeUndefined()
})

it('показывает безопасное сообщение об ошибке 400 без потери введённых данных', async () => {
  const client = await renderProfile()
  const user = userEvent.setup()
  server.use(
    http.post(api + '/me', () => HttpResponse.json({ detail: 'Адрес занят' }, { status: 400 })),
  )
  const input = screen.getByLabelText('Электронная почта')
  await user.clear(input)
  await user.type(input, 'another@example.org')
  await user.type(screen.getByLabelText('Текущий пароль для смены почты'), 'test')
  await user.click(screen.getByRole('button', { name: 'Сохранить изменения' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Адрес занят')
  expect(input).toHaveValue('another@example.org')
  expect(client.getQueryData(['session'])).toEqual(profile)
})
