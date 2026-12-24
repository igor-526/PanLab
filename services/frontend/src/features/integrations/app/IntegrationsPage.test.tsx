import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { http, HttpResponse } from 'msw'
import { afterEach, expect, it, vi } from 'vitest'
import {
  RouterProvider,
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
} from '@tanstack/react-router'
import { server } from '@/test/setup'
import { IntegrationsPage } from './IntegrationsPage'
import { buildGuides, TOKEN_PLACEHOLDER } from '../services/guides'

const api = 'http://localhost/api/auth/integration-token'
const none = { exists: false, created_at: null, rotated_at: null }
const present = { exists: true, created_at: '2026-12-01T10:00:00Z', rotated_at: null }
const issuedBody = (token: string) => ({
  token,
  created_at: '2026-12-01T10:00:00Z',
  rotated_at: null,
})

async function screenWith() {
  const root = createRootRoute({ component: IntegrationsPage })
  const router = createRouter({
    routeTree: root.addChildren([createRoute({ getParentRoute: () => root, path: '/' })]),
    history: createMemoryHistory({ initialEntries: ['/'] }),
  })
  const client = new QueryClient()
  await router.load()
  render(
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
  return client
}

afterEach(() => localStorage.clear())

it('создаёт токен, показывает значение один раз и копирует показанное', async () => {
  const user = userEvent.setup()
  let state: object = none
  server.use(
    http.get(api, () => HttpResponse.json(state)),
    http.post(api, () => {
      state = present
      return HttpResponse.json(issuedBody('pl_secret'))
    }),
  )
  const client = await screenWith()
  await user.click(await screen.findByRole('button', { name: 'Создать токен' }))
  const link = await screen.findByRole('textbox', { name: 'Ссылка подключения' })
  expect(link).toHaveValue('http://localhost:8811/t/pl_secret/mcp')
  expect(screen.getByRole('textbox', { name: 'Токен' })).toHaveValue('pl_secret')
  expect(screen.getByText(/больше не покажется/)).toBeInTheDocument()
  expect(screen.getAllByText(/pl_secret/).length).toBeGreaterThan(0)
  await user.click(screen.getByRole('button', { name: 'Копировать: Токен' }))
  expect(await navigator.clipboard.readText()).toBe('pl_secret')
  expect(await screen.findByRole('button', { name: 'Копировать: Токен' })).toHaveTextContent(
    'Скопировано',
  )
  expect(
    JSON.stringify(
      client
        .getQueryCache()
        .getAll()
        .map((q) => q.state.data),
    ),
  ).not.toContain('pl_secret')
  await user.click(screen.getByRole('button', { name: 'Закрыть' }))
  expect(screen.queryByText(/pl_secret$/)).not.toBeInTheDocument()
  expect(screen.getByText(/pl_••••••••/)).toBeInTheDocument()
  expect(localStorage.length).toBe(0)
  expect(sessionStorage.length).toBe(0)
  expect(screen.getAllByText(new RegExp(TOKEN_PLACEHOLDER)).length).toBeGreaterThan(0)
})

it('отмена в диалоге не вызывает запросов, перевыпуск и отзыв работают', async () => {
  const user = userEvent.setup()
  let state: object = present
  const posts = vi.fn()
  const deletes = vi.fn()
  server.use(
    http.get(api, () => HttpResponse.json(state)),
    http.post(api, () => {
      posts()
      return HttpResponse.json(issuedBody('pl_new'))
    }),
    http.delete(api, () => {
      deletes()
      state = none
      return new HttpResponse(null, { status: 204 })
    }),
  )
  await screenWith()
  await user.click(await screen.findByRole('button', { name: 'Перевыпустить' }))
  expect(screen.getByRole('alertdialog')).toHaveTextContent('сразу перестанет работать')
  await user.click(screen.getByRole('button', { name: 'Отмена' }))
  expect(posts).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'Перевыпустить' }))
  await user.click(
    within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Перевыпустить' }),
  )
  expect(await screen.findByRole('textbox', { name: 'Токен' })).toHaveValue('pl_new')
  await user.click(screen.getByRole('button', { name: 'Закрыть' }))
  await user.click(screen.getByRole('button', { name: 'Отозвать' }))
  await user.click(
    within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Отозвать' }),
  )
  expect(await screen.findByRole('button', { name: 'Создать токен' })).toBeInTheDocument()
  expect(deletes).toHaveBeenCalledTimes(1)
})

it('показывает ошибку загрузки и сообщает о неудачном копировании', async () => {
  const user = userEvent.setup()
  server.use(http.get(api, () => HttpResponse.error()))
  await screenWith()
  expect(await screen.findByRole('alert')).toHaveTextContent('Не удалось подключиться')
  server.use(
    http.get(api, () => HttpResponse.json(none)),
    http.post(api, () => HttpResponse.json(issuedBody('pl_x'))),
  )
  await user.click(screen.getByRole('button', { name: 'Повторить' }))
  await user.click(await screen.findByRole('button', { name: 'Создать токен' }))
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: { writeText: () => Promise.reject(new Error('denied')) },
  })
  await user.click(await screen.findByRole('button', { name: 'Копировать: Токен' }))
  expect(await screen.findAllByText(/Не удалось скопировать/)).not.toHaveLength(0)
})

it('собирает инструкции с токеном и без него', () => {
  const root = 'https://mcp.example.ru'
  const withToken = JSON.stringify(buildGuides(root, 'pl_abc'))
  expect(withToken).toContain('https://mcp.example.ru/t/pl_abc/mcp')
  expect(withToken).toContain('Bearer pl_abc')
  expect(withToken).not.toContain(TOKEN_PLACEHOLDER)
  const without = buildGuides(root, null)
  expect(JSON.stringify(without)).toContain(TOKEN_PLACEHOLDER)
  expect(without.map((guide) => guide.id)).toEqual(['chatgpt', 'gemini', 'claude', 'other'])
})
