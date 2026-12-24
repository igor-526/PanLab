import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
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

const options = ['А', 'Б', 'В'].map((label) => ({ uuid: crypto.randomUUID(), label }))
const [optionA, optionB, optionC] = options as [
  (typeof options)[number],
  (typeof options)[number],
  (typeof options)[number],
]
const dictionary = {
  ...name,
  uuid: crypto.randomUUID(),
  key: 'zona',
  title: 'Зона',
  type: 'dictionary',
  movable: true,
  configurable: true,
  pinned: false,
  multiple: true,
  options,
}
const dictionaryPath = '/rows/' + uuid + '/cells/' + dictionary.uuid
function dictionaryData(value: unknown, column: object = dictionary) {
  return {
    columns: [name, column],
    rows: [
      {
        ...row,
        values: { ...row.values, zona: value },
        endpoints: { ...row.endpoints, zona: '/api/cosmetics' + dictionaryPath },
      },
    ],
  }
}

it('проверяет прежние типы, режим, состав и порядок значений справочника', async () => {
  const scalars = {
    text: 'Текст',
    integer: 3,
    decimal: 4.25,
    boolean: true,
    date: '2026-12-24',
    time: '01:15',
    datetime: '2026-12-24T00:00:00Z',
  }
  for (const [type, value] of Object.entries(scalars)) {
    const column = { ...dictionary, type, multiple: false, options: [] }
    const oldColumn = { ...column, multiple: false, options: [] }
    server.use(http.get(api, () => HttpResponse.json(dictionaryData(value, oldColumn))))
    await expect(readTable()).rejects.toThrow('неожиданный ответ')
    server.use(
      http.get(api, () =>
        HttpResponse.json({
          ...dictionaryData(value),
          columns: [name, { ...column, multiple: null, options: null }],
        }),
      ),
    )
    await expect(readTable()).resolves.toMatchObject({ rows: [{ values: { zona: value } }] })
  }
  for (const [value, column] of [
    [[], dictionary],
    ['А', dictionary],
    [[optionA.uuid, optionA.uuid], dictionary],
    [[optionC.uuid, optionA.uuid], dictionary],
    [[crypto.randomUUID()], dictionary],
    [[optionA.uuid, optionC.uuid], { ...dictionary, multiple: false }],
    [[optionA.uuid], { ...dictionary, options: [...options, optionA] }],
  ] as const) {
    server.use(http.get(api, () => HttpResponse.json(dictionaryData(value, column))))
    await expect(readTable()).rejects.toThrow('неожиданный ответ')
  }
  server.use(http.get(api, () => HttpResponse.json(dictionaryData([optionA.uuid, optionC.uuid]))))
  await expect(readTable()).resolves.toMatchObject({
    rows: [{ values: { zona: [optionA.uuid, optionC.uuid] } }],
  })
})

it('отмечает варианты клавиатурой, переставляет их вверх и сохраняет один раз снаружи', async () => {
  let value: string[] | null = null
  const read = vi.fn(() => HttpResponse.json(dictionaryData(value)))
  const post = vi.fn(async ({ request }: { request: Request }) => {
    const body: unknown = await request.json()
    if (body && typeof body === 'object' && 'zona' in body)
      value = Array.isArray(body.zona) ? body.zona : null
    return empty()
  })
  server.use(http.get(api, read), http.post(api + dictionaryPath, post))
  const user = setup()
  const trigger = await screen.findByRole('button', { name: 'Зона, Не выбрано' })
  trigger.focus()
  await user.keyboard('{Enter}')
  const list = within(await screen.findByRole('list', { name: 'Варианты' }))
  const buttons = () => list.getAllByRole('button')
  expect(buttons().map((button) => button.textContent)).toEqual(['А', 'Б', 'В'])
  expect(buttons()[0]).toHaveFocus()
  await user.keyboard('{End}[Space]')
  expect(buttons().map((button) => button.textContent)).toEqual(['В', 'А', 'Б'])
  expect(buttons()[0]).toHaveFocus()
  await user.keyboard('{ArrowDown}{Enter}')
  expect(buttons().map((button) => button.textContent)).toEqual(['А', 'В', 'Б'])
  expect(buttons()[0]).toHaveFocus()
  expect(post).not.toHaveBeenCalled()
  await user.click(screen.getByRole('heading'))
  expect(await screen.findByRole('button', { name: 'Зона, А (+1)' })).toBeVisible()
  expect(value).toEqual([optionA.uuid, optionC.uuid])
  expect(post).toHaveBeenCalledTimes(1)
  expect(read).toHaveBeenCalledTimes(2)

  await user.click(screen.getByRole('button', { name: 'Зона, А (+1)' }))
  await user.click(screen.getByRole('button', { name: 'А', pressed: true }))
  expect(
    screen.getAllByRole('button', { pressed: true }).map((button) => button.textContent),
  ).toEqual(['В'])
  await user.keyboard('{Escape}')
  expect(screen.getByRole('button', { name: 'Зона, А (+1)' })).toHaveFocus()
  expect(post).toHaveBeenCalledTimes(1)

  await user.keyboard('{Enter}')
  await user.click(screen.getByRole('button', { name: 'А', pressed: true }))
  await user.click(screen.getByRole('button', { name: 'В', pressed: true }))
  await user.keyboard('{End}{Tab}')
  expect(await screen.findByRole('button', { name: 'Зона, Не выбрано' })).toHaveFocus()
  expect(value).toBeNull()
  expect(post).toHaveBeenCalledTimes(2)
})
it('сохраняет одиночный выбор сразу, после ошибки сохраняет черновик и повторяет запрос', async () => {
  let value: unknown = [optionB.uuid]
  const post = vi.fn(async ({ request }: { request: Request }) => {
    const body = await request.json()
    value = body.zona
    return empty()
  })
  server.use(
    http.get(api, () =>
      HttpResponse.json(dictionaryData(value, { ...dictionary, multiple: false })),
    ),
    http.post(api + dictionaryPath, error, { once: true }),
    http.post(api + dictionaryPath, post),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Зона, Б' }))
  await user.click(screen.getByRole('button', { name: 'А', pressed: false }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Ошибка операции')
  expect(screen.getByRole('button', { name: 'А', pressed: true })).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Обновить таблицу' }))
  expect(screen.getByRole('button', { name: 'А', pressed: true })).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('button', { name: 'Зона, А' })).toBeVisible()
  expect(post).toHaveBeenCalledTimes(1)
  await user.click(screen.getByRole('button', { name: 'Зона, А' }))
  await user.click(screen.getByRole('button', { name: 'А', pressed: true }))
  expect(await screen.findByRole('button', { name: 'Зона, Не выбрано' })).toBeVisible()
  expect(value).toBeNull()
  expect(post).toHaveBeenCalledTimes(2)
})

it('показывает удалённый вариант после повторного чтения и позволяет исправить черновик', async () => {
  let revised = false
  let saved: unknown = null
  const post = vi.fn(async ({ request }: { request: Request }) => {
    saved = await request.json()
    return empty()
  })
  server.use(
    http.get(api, () =>
      HttpResponse.json(
        revised
          ? dictionaryData(saved ? [optionA.uuid] : null, {
              ...dictionary,
              options: [optionA, optionB],
            })
          : dictionaryData(null),
      ),
    ),
    http.post(
      api + dictionaryPath,
      () => {
        revised = true
        return error()
      },
      { once: true },
    ),
    http.post(api + dictionaryPath, post),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Зона, Не выбрано' }))
  for (const name of ['В', 'А'])
    await user.click(screen.getByRole('button', { name, pressed: false }))
  await user.click(screen.getByRole('heading'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Ошибка операции')
  await user.click(screen.getByRole('button', { name: 'Обновить таблицу' }))
  await user.click(await screen.findByRole('button', { name: 'В (удалён)', pressed: true }))
  expect(screen.queryByRole('button', { name: 'В (удалён)' })).not.toBeInTheDocument()
  await user.click(screen.getByRole('heading'))
  expect(await screen.findByRole('button', { name: 'Зона, А' })).toBeVisible()
  expect(saved).toEqual({ zona: [optionA.uuid] })
  expect(post).toHaveBeenCalledTimes(1)
})

it('создаёт справочник и сохраняет идентификаторы при переименовании, отменяет опасные правки', async () => {
  const postCreate = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toMatchObject({
      title: 'Тип',
      type: 'dictionary',
      multiple: true,
      options: [{ label: 'Второй' }, { label: 'Straße' }],
    })
    return empty()
  })
  const postUpdate = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toMatchObject({
      type: 'dictionary',
      multiple: true,
      options: [{ ...optionA, label: 'Альфа' }, optionB, optionC],
    })
    return empty()
  })
  server.use(
    http.get(api, () => HttpResponse.json(dictionaryData(null))),
    http.get(api + '/columns/preview', () => HttpResponse.json({ key: 'zona' })),
    http.post(api + '/columns', postCreate),
    http.post(api + '/columns/' + dictionary.uuid, postUpdate),
  )
  const user = setup()
  const button = (name: string) => screen.getByRole('button', { name })
  const open = async () => {
    await user.click(button('Меню колонки Зона'))
    await user.click(screen.getByRole('menuitem', { name: 'Настройки' }))
  }
  await user.click(await screen.findByRole('button', { name: 'Добавить колонку' }))
  await user.type(screen.getByLabelText('Название'), 'Тип')
  await user.selectOptions(screen.getByLabelText('Тип'), 'dictionary')
  await user.click(screen.getByLabelText('Разрешить несколько значений'))
  await user.click(button('Добавить вариант'))
  await user.click(button('Создать'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Введите название варианта')
  await user.type(screen.getByLabelText('Вариант 1'), 'Не выбрано')
  await user.click(button('Создать'))
  expect(await screen.findByRole('alert')).toHaveTextContent('зарезервировано')
  await user.clear(screen.getByLabelText('Вариант 1'))
  await user.type(screen.getByLabelText('Вариант 1'), 'Straße')
  await user.click(button('Добавить вариант'))
  await user.type(screen.getByLabelText('Вариант 2'), ' STRASSE ')
  await user.click(button('Создать'))
  expect(await screen.findAllByRole('alert')).toHaveLength(2)
  expect(postCreate).not.toHaveBeenCalled()
  await user.clear(screen.getByLabelText('Вариант 2'))
  await user.type(screen.getByLabelText('Вариант 2'), 'Второй')
  await user.click(button('Поднять вариант 2'))
  await user.click(button('Создать'))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(postCreate).toHaveBeenCalledTimes(1)

  await open()
  await user.click(button('Удалить вариант 2'))
  expect(screen.getByRole('status')).toHaveTextContent('будут очищены целиком')
  await user.click(screen.getByLabelText('Разрешить несколько значений'))
  expect(screen.getByRole('status')).toHaveTextContent('останется первый')
  await user.click(button('Отмена'))
  expect(postUpdate).not.toHaveBeenCalled()
  await open()
  expect(screen.getByLabelText('Вариант 2')).toHaveValue('Б')
  await user.clear(screen.getByLabelText('Вариант 1'))
  await user.type(screen.getByLabelText('Вариант 1'), 'Альфа')
  await user.click(button('Сохранить'))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(postUpdate).toHaveBeenCalledTimes(1)
})
