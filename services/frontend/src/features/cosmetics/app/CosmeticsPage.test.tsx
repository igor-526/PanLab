import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, it, vi } from 'vitest'
import { server } from '@/test/setup'
import { CosmeticsPage } from './CosmeticsPage'
import { readTable } from '../services/cosmetics'
const api = 'http://localhost/api/cosmetics'
const style = { hint: '', align: 'left', bold: false, italic: false, underline: false }
const name = {
  uuid: '00000000-0000-0000-0000-000000000000',
  key: 'name',
  type: 'text',
  title: 'Наименование',
  editable: true,
  header: style,
  cell: style,
  fill: null,
  movable: false,
  pinned: true,
  configurable: false,
  filterable: false,
  sortable: false,
}
const uuid = crypto.randomUUID()
const row = { uuid, values: { name: 'Крем' }, endpoints: { name: '/api/cosmetics/rows/' + uuid } }
const data = { columns: [name], rows: [row] }
const empty = () => new HttpResponse(null, { status: 204 })
const error = () => HttpResponse.json({ detail: 'Ошибка операции' }, { status: 400 })
function setup() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <CosmeticsPage />
    </QueryClientProvider>,
  )
  return userEvent.setup()
}
it('отклоняет пустой ответ и подмену адреса записи', async () => {
  for (const response of [
    empty(),
    HttpResponse.json({ ...data, rows: [{ ...row, endpoints: { name: '/api/auth/logout' } }] }),
  ]) {
    server.use(http.get(api, () => response))
    await expect(readTable()).rejects.toThrow('неожиданный ответ')
  }
})
it('повторяет загрузку и позволяет создать первую строку', async () => {
  let added = false
  server.use(
    http.get(api, error, { once: true }),
    http.get(api, () => HttpResponse.json(added ? data : { columns: [name], rows: [] })),
    http.post(api + '/rows', async ({ request }) => {
      added = (await request.text()) === JSON.stringify({ name: 'Крем' })
      return empty()
    }),
  )
  const user = setup()
  expect(screen.getByRole('status')).toBeVisible()
  await user.click(await screen.findByText('Обновить таблицу'))
  await user.click(await screen.findByText('Добавить средство'))
  await user.type(screen.getByLabelText('Наименование'), 'Крем')
  await user.click(screen.getByText('Создать'))
  expect(await screen.findByText('Крем')).toBeVisible()
})
it('не теряет черновик при ошибке, повторяет запись и отменяет следующую по Escape', async () => {
  const post = vi.fn(empty)
  server.use(
    http.get(api, () => HttpResponse.json(data)),
    http.post(api + '/rows/' + uuid, error, { once: true }),
    http.post(api + '/rows/' + uuid, post),
  )
  const user = setup()
  await user.click(await screen.findByText('Крем'))
  const input = screen.getByRole('textbox')
  await user.type(input, ' для рук')
  await user.click(screen.getByRole('heading'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Ошибка операции')
  expect(input).toHaveValue('Крем для рук')
  await user.click(screen.getByLabelText('Сохранить'))
  await waitFor(() => expect(input).not.toBeInTheDocument())
  await user.click(screen.getByText('Крем'))
  await user.keyboard('2{Escape}')
  expect(screen.getByText('Крем')).toBeVisible()
  expect(post).toHaveBeenCalledTimes(1)
})
