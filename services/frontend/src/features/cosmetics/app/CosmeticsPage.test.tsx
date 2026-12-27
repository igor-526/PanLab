import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, it, vi } from 'vitest'
import { server } from '@/test/setup'
import { formulaLength } from '@/types/table'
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
  filterable: true,
  sortable: true,
  operators: ['equals', 'contains', 'regex'],
  formula: null,
}
const uuid = crypto.randomUUID()
const row = {
  uuid,
  values: { name: 'Крем' },
  endpoints: { name: '/api/cosmetics/rows/' + uuid },
  formula_issues: {},
}
const data = {
  columns: [name],
  rows: [row],
  total: 1,
  limit: 50,
  offset: 0,
  formula_context: 'context',
}
const empty = () => new HttpResponse(null, { status: 204 })
const error = () => HttpResponse.json({ detail: 'Ошибка операции' }, { status: 400 })
function setup() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <CosmeticsPage onColumnSelection={vi.fn()} />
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
    http.get(api, () => HttpResponse.json(added ? data : { ...data, rows: [] })),
    http.post(api + '/rows', async ({ request }) => {
      added = (await request.text()) === JSON.stringify({ name: 'Крем' })
      return empty()
    }),
  )
  const user = setup()
  expect(screen.getByRole('status')).toBeVisible()
  await user.click(await screen.findByText('Обновить таблицу'))
  await user.click(await screen.findByRole('button', { name: 'Добавить средство' }))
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
    ...data,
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

const formulaColumn = {
  ...name,
  uuid: crypto.randomUUID(),
  key: 'cena_za_ml',
  title: 'Цена за мл',
  type: 'decimal',
  editable: false,
  movable: true,
  pinned: false,
  configurable: true,
  formula: { expression: '6 / 2', revision: 1 },
}
const withFormula = {
  ...data,
  columns: [name, formulaColumn],
  rows: [{ ...row, values: { ...row.values, cena_za_ml: 3 } }],
}

it('проверяет черновик формулы без сохранения и очищает устаревший предпросмотр', async () => {
  const preview = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toEqual({
      type: 'decimal',
      expression: '3 / 2',
      context: data.formula_context,
    })
    return HttpResponse.json({ rows: [] })
  })
  const post = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toMatchObject({
      title: 'Цена за мл',
      type: 'decimal',
      editable: false,
      formula: { expression: '6 / 2', context: data.formula_context },
    })
    return empty()
  })
  server.use(
    http.get(api, () => HttpResponse.json({ ...data, rows: [] })),
    http.get(api + '/columns/preview', () => HttpResponse.json({ key: 'cena_za_ml' })),
    http.post(api + '/columns/formula-preview', preview),
    http.post(api + '/columns', post),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Добавить колонку' }))
  const dialog = within(screen.getByRole('dialog'))
  expect(dialog.getByLabelText('Способ заполнения')).toHaveValue('manual')
  await user.selectOptions(dialog.getByLabelText('Тип'), 'dictionary')
  await user.selectOptions(dialog.getByLabelText('Способ заполнения'), 'formula')
  expect(dialog.getByLabelText('Тип результата')).toHaveValue('text')
  expect(dialog.queryByRole('option', { name: 'Справочник' })).not.toBeInTheDocument()
  expect(dialog.getByRole('link', { name: /Справка/ })).toHaveAttribute('href', '/formulas.html')
  await user.type(dialog.getByLabelText('Название'), formulaColumn.title)
  await user.selectOptions(dialog.getByLabelText('Тип результата'), 'decimal')
  const expression = dialog.getByRole('textbox', { name: 'Формула' })
  await user.click(dialog.getByRole('button', { name: 'Проверить' }))
  expect(await dialog.findByRole('alert')).toHaveTextContent('Введите формулу')
  await user.type(expression, '3 / 2')
  await user.click(dialog.getByRole('button', { name: 'Проверить' }))
  expect(await dialog.findByText(/Формула прошла проверку/)).toBeVisible()
  expect(preview).toHaveBeenCalledTimes(1)
  expect(post).not.toHaveBeenCalled()
  await user.clear(expression)
  await user.type(expression, '6 / 2')
  expect(dialog.queryByText('Предпросмотр')).not.toBeInTheDocument()
  await user.click(dialog.getByRole('button', { name: 'Создать' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(post).toHaveBeenCalledTimes(1)
})

it('вставляет ссылку по UUID, когда экранированное имя превышает лимит формулы', async () => {
  const source = {
    ...name,
    uuid: crypto.randomUUID(),
    key: 'source',
    title: '\\'.repeat(formulaLength / 2),
    configurable: true,
    movable: true,
    pinned: false,
  }
  const reference = `col_id("${source.uuid}")`
  const preview = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toEqual({
      type: 'text',
      expression: reference,
      context: data.formula_context,
    })
    return HttpResponse.json({ rows: [] })
  })
  server.use(
    http.get(api, () => HttpResponse.json({ ...data, columns: [name, source], rows: [] })),
    http.post(api + '/columns/formula-preview', preview),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Добавить колонку' }))
  const dialog = within(screen.getByRole('dialog'))
  await user.selectOptions(dialog.getByLabelText('Способ заполнения'), 'formula')
  await user.click(dialog.getByText('Источники формулы'))
  await user.selectOptions(dialog.getByRole('combobox', { name: 'Колонка' }), source.uuid)
  expect(dialog.getByText(reference)).toBeVisible()
  await user.click(dialog.getByRole('button', { name: 'Вставить ссылку' }))
  expect(dialog.getByRole('textbox', { name: 'Формула' })).toHaveValue(reference)
  await user.click(dialog.getByRole('button', { name: 'Проверить' }))
  expect(await dialog.findByText(/Формула прошла проверку/)).toBeVisible()
  expect(preview).toHaveBeenCalledTimes(1)
})

it('сохраняет черновик при конфликте и проверяет его после явного принятия новых данных', async () => {
  const latest = { context: 'new-context', expression: '90 / 2', revision: 2 }
  let updated = false
  const preview = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toEqual({
      column: formulaColumn.uuid,
      type: 'decimal',
      expression: '5 / 2',
      context: latest.context,
      revision: latest.revision,
    })
    return HttpResponse.json({ rows: [{ uuid, name: 'Крем', value: 2.5, issue: null }] })
  })
  const staleSave = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toMatchObject({
      formula: { expression: '5 / 2', context: data.formula_context, revision: 1 },
    })
    updated = true
    return HttpResponse.json(
      { detail: 'Формула уже изменилась. Обновите таблицу' },
      { status: 400 },
    )
  })
  const save = vi.fn(async ({ request }: { request: Request }) => {
    expect(await request.json()).toMatchObject({
      formula: { expression: '5 / 2', context: latest.context, revision: latest.revision },
    })
    return empty()
  })
  const path = api + '/columns/' + formulaColumn.uuid
  server.use(
    http.get(api, () =>
      HttpResponse.json(
        updated
          ? {
              ...withFormula,
              formula_context: latest.context,
              columns: [
                name,
                {
                  ...formulaColumn,
                  formula: { expression: latest.expression, revision: latest.revision },
                },
              ],
            }
          : withFormula,
      ),
    ),
    http.get(api + '/columns/preview', () => HttpResponse.json({ key: formulaColumn.key })),
    http.post(api + '/columns/formula-preview', preview),
    http.post(path, staleSave, { once: true }),
    http.post(path, save),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Меню колонки Цена за мл' }))
  await user.click(screen.getByRole('menuitem', { name: 'Настройки' }))
  const dialog = within(screen.getByRole('dialog'))
  const button = (name: string) => dialog.getByRole('button', { name })
  const expression = dialog.getByRole('textbox', { name: 'Формула' })
  expect(expression).toHaveValue(formulaColumn.formula.expression)
  expect(dialog.getByLabelText('Тип результата')).toBeDisabled()
  await user.clear(expression)
  await user.type(expression, '5 / 2')
  await user.click(button('Сохранить'))
  expect(await dialog.findByRole('alert')).toHaveTextContent('Формула уже изменилась')
  await user.click(button('Обновить данные формулы'))
  expect(await dialog.findByText(latest.expression)).toBeVisible()
  expect(expression).toHaveValue('5 / 2')
  expect(button('Проверить')).toBeDisabled()
  expect(button('Сохранить')).toBeDisabled()
  await user.click(button('Принять обновлённые данные'))
  expect(button('Сохранить')).toBeDisabled()
  await user.click(button('Проверить'))
  expect(await dialog.findByText('2,5')).toBeVisible()
  await user.click(button('Сохранить'))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(preview).toHaveBeenCalledTimes(1)
  expect(save).toHaveBeenCalledTimes(1)
})

it('форматирует результат и отличает ошибку деления от пустого результата без редактирования', async () => {
  const diagnosed = (kind: string, message: string) => ({
    ...row,
    uuid: crypto.randomUUID(),
    values: { ...row.values, cena_za_ml: null },
    endpoints: { name: '' },
    formula_issues: { cena_za_ml: { kind, message } },
  })
  const rows = [
    { ...withFormula.rows[0]!, values: { ...row.values, cena_za_ml: 2.5 } },
    diagnosed('error', 'Деление на ноль'),
    diagnosed('empty', 'Не указан объём'),
  ].map((item) => ({ ...item, endpoints: { name: '/api/cosmetics/rows/' + item.uuid } }))
  server.use(http.get(api, () => HttpResponse.json({ ...withFormula, rows })))
  const user = setup()
  expect(await screen.findByRole('img', { name: 'Формула' })).toHaveTextContent('ƒx')
  const result = screen.getByRole('cell', { name: '2,5' })
  expect(screen.getByRole('cell', { name: /Ошибка.*Деление на ноль/ })).toBeVisible()
  expect(screen.getByRole('cell', { name: /Пусто.*Не указан объём/ })).toBeVisible()
  expect(within(result).queryByRole('button')).not.toBeInTheDocument()
  await user.click(result)
  expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
})

it('показывает агрегаты и зависимости предпросмотра и источники с ƒx', async () => {
  const source = {
    ...formulaColumn,
    uuid: crypto.randomUUID(),
    key: 'za_ml',
    title: 'За мл',
    type: 'decimal',
    editable: false,
    formula: { expression: 'col("Цена") / col("Объём")', revision: 1 },
  }
  const preview = vi.fn(async () =>
    HttpResponse.json({
      rows: [],
      aggregates: [{ expression: 'sum(col("Цена"))', value: 100, issue: null }],
      dependencies: [{ uuid: source.uuid, title: 'За мл', formula: true }],
      warnings: ['Формула зависит от «За мл», которая даёт ошибку на 1 строках'],
    }),
  )
  server.use(
    http.get(api, () => HttpResponse.json({ ...data, columns: [name, source], rows: [] })),
    http.get(api + '/columns/preview', () => HttpResponse.json({ key: 'dorozhe' })),
    http.post(api + '/columns/formula-preview', preview),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Добавить колонку' }))
  const dialog = within(screen.getByRole('dialog'))
  await user.selectOptions(dialog.getByLabelText('Способ заполнения'), 'formula')
  await user.type(dialog.getByLabelText('Название'), 'Дороже')
  await user.click(dialog.getByText('Источники формулы'))
  expect(dialog.getByRole('option', { name: /ƒx\s*За мл/ })).toBeInTheDocument()
  await user.type(dialog.getByRole('textbox', { name: 'Формула' }), 'sum(col("Цена"))')
  await user.click(dialog.getByRole('button', { name: 'Проверить' }))
  const aggregates = await dialog.findByRole('list', { name: 'Агрегаты' })
  expect(within(aggregates).getByText('sum(col("Цена"))')).toBeVisible()
  expect(within(aggregates).getByText(/общее для таблицы/)).toBeVisible()
  expect(dialog.getByText(/Зависимости:\s*ƒx За мл/)).toBeVisible()
  expect(dialog.getByText(/даёт ошибку на 1 строках/)).toBeVisible()
})

it('показывает ошибку удаления с перечнем зависимых формул', async () => {
  const column = { ...formulaColumn, key: 'cena', title: 'Цена', formula: null, editable: true }
  const rows = [{ ...row, values: { ...row.values, cena: null } }]
  server.use(
    http.get(api, () =>
      HttpResponse.json({
        ...data,
        columns: [name, { ...column, type: 'decimal' }],
        rows: rows.map((item) => ({
          ...item,
          endpoints: {
            ...item.endpoints,
            cena: '/api/cosmetics/rows/' + uuid + '/cells/' + column.uuid,
          },
        })),
      }),
    ),
    http.delete(api + '/columns/' + column.uuid, () =>
      HttpResponse.json(
        {
          detail:
            'Колонка используется в формулах «За мл», «Дороже». Сначала измените или удалите эти формулы',
        },
        { status: 400 },
      ),
    ),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Меню колонки Цена' }))
  await user.click(screen.getByRole('menuitem', { name: 'Удалить колонку' }))
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Удалить' }))
  expect(await within(screen.getByRole('dialog')).findByRole('alert')).toHaveTextContent(
    '«За мл», «Дороже»',
  )
})
