import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, it, vi } from 'vitest'
import { server } from '@/test/setup'
import { KnowledgePage } from './KnowledgePage'
import { list } from '../services/knowledge'

const route = vi.hoisted(() => ({
  navigate: vi.fn(),
  article: undefined as string | undefined,
  blocker: undefined as
    { disabled?: boolean; enableBeforeUnload?: boolean; shouldBlockFn: () => boolean } | undefined,
}))
vi.mock('@tanstack/react-router', () => ({
  useNavigate: () => route.navigate,
  useSearch: () => ({ article: route.article }),
  useBlocker: (options: typeof route.blocker) => {
    route.blocker = options
  },
}))

const api = 'http://localhost/api/knowledge/'
const folder = { uuid: crypto.randomUUID(), name: 'Книги', parent_uuid: null }
const first = { uuid: crypto.randomUUID(), name: 'Первая', parent_uuid: null }
const second = { uuid: crypto.randomUUID(), name: 'Вторая', parent_uuid: null }
const button = (name: string) => screen.getByRole('button', { name })
const error = () => HttpResponse.json({ detail: 'Команда отклонена' }, { status: 400 })
const ok = () => new HttpResponse(null, { status: 204 })

function setup(article?: string) {
  route.article = article
  const client = new QueryClient()
  render(
    <QueryClientProvider client={client}>
      <KnowledgePage />
    </QueryClientProvider>,
  )
  return userEvent.setup()
}

it('проверяет структуру элементов и не принимает 204 вместо списка', async () => {
  for (const response of [HttpResponse.json([{ name: 'Название' }]), ok()]) {
    server.use(http.get(api + 'folders', () => response))
    await expect(list('folders')).rejects.toThrow('неожиданный ответ')
  }
})

it('показывает загрузку, ошибку и пустое дерево после повтора', async () => {
  server.use(
    http.get(api + 'folders', error),
    http.get(api + 'articles', () => HttpResponse.json([])),
  )
  const user = setup()
  expect(screen.getByRole('status')).toHaveTextContent('Загрузка дерева')
  expect(await screen.findByRole('alert')).toHaveTextContent('Команда отклонена')
  server.use(http.get(api + 'folders', () => HttpResponse.json([])))
  await user.click(button('Повторить'))
  expect(await screen.findByText('Здесь пока пусто.')).toBeVisible()
})

it('перемещает несколько статей одним запросом и обновляет дерево', async () => {
  let body: unknown
  server.use(
    http.get(api + 'folders', () => HttpResponse.json([folder])),
    http.get(api + 'articles', () =>
      HttpResponse.json(
        [first, second].map((item) => ({ ...item, parent_uuid: body ? folder.uuid : null })),
      ),
    ),
    http.post(api + 'articles/move', async ({ request }) => {
      body = await request.json()
      return ok()
    }),
  )
  const user = setup()
  await user.click(await screen.findByLabelText('Выбрать Первая'))
  expect(screen.getByLabelText('Выбрать Книги')).toBeDisabled()
  await user.click(screen.getByLabelText('Выбрать Вторая'))
  await user.click(button('Переместить'))
  await user.selectOptions(screen.getByLabelText('Расположение'), folder.uuid)
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Переместить' }))
  expect(await screen.findByTitle('Книги / Первая')).toBeVisible()
  expect(screen.getByTitle('Книги / Вторая')).toBeVisible()
  expect(body).toEqual({ uuids: [second.uuid, first.uuid], target_folder_uuid: folder.uuid })
})

it('запрашивает подтверждение удаления и сохраняет выбор при отказе сервера', async () => {
  const remove = vi.fn(error)
  server.use(
    http.get(api + 'folders', () => HttpResponse.json([folder])),
    http.get(api + 'articles', () => HttpResponse.json([])),
    http.post(api + 'folders/delete', remove),
  )
  const user = setup()
  await user.click(await screen.findByLabelText('Выбрать Книги'))
  await user.click(button('Удалить'))
  await user.click(button('Отмена'))
  expect(remove).not.toHaveBeenCalled()
  await user.click(button('Удалить'))
  await user.click(within(screen.getByRole('dialog')).getByText('Удалить'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Команда отклонена')
  await user.click(button('Отмена'))
  expect(screen.getByLabelText('Выбрать Книги')).toBeChecked()
})

it('предупреждает при смене статьи и уходе, сохраняет черновик при сбое записи', async () => {
  // JSDOM не измеряет выделение и положение курсора.
  Object.assign(Range.prototype, {
    getClientRects: () => [],
    getBoundingClientRect: () => new DOMRect(),
  })
  document.elementFromPoint = () => null
  const confirm = vi.spyOn(window, 'confirm')
  const path = api + 'articles/' + first.uuid
  let body: unknown
  server.use(
    http.get(api + 'folders', () => HttpResponse.json([])),
    http.get(api + 'articles', () => HttpResponse.json([first, second])),
    http.get(path, () => HttpResponse.json({ ...first, markdown: '' })),
    http.post(path, error),
  )
  const user = setup(first.uuid)
  await user.click(await screen.findByText('Редактировать'))
  const editor = await screen.findByLabelText('Текст статьи', {}, { timeout: 5000 })
  await user.type(editor, 'Черновик')
  await waitFor(() => expect(button('Сохранить')).toBeEnabled())
  expect(route.blocker).toMatchObject({ disabled: false, enableBeforeUnload: true })
  confirm.mockReturnValueOnce(false)
  expect(route.blocker?.shouldBlockFn()).toBe(true)
  confirm.mockReturnValueOnce(false)
  await user.click(button('Отмена'))
  expect(editor).toHaveTextContent('Черновик')
  await user.click(button('Сохранить'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Команда отклонена')
  expect(editor).toHaveTextContent('Черновик')
  server.use(
    http.post(path, async ({ request }) => {
      body = await request.json()
      return ok()
    }),
  )
  await user.click(button('Сохранить'))
  expect(await screen.findByText('Редактировать')).toBeVisible()
  expect(route.blocker).toMatchObject({ disabled: true, enableBeforeUnload: false })
  expect(body).toEqual({ markdown: expect.stringContaining('Черновик') })
  confirm.mockRestore()
})
