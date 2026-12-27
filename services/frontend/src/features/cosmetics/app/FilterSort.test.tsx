import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { afterEach, expect, it, vi } from 'vitest'
import { server } from '@/test/setup'
import { buildFilter, buildSort, newCondition, newGroup } from '@/lib/tableQuery'
import { CosmeticsPage } from './CosmeticsPage'

const api = 'http://localhost/api/cosmetics'
const style = { hint: '', align: 'left', bold: false, italic: false, underline: false }
const base = {
  type: 'text',
  editable: true,
  header: style,
  cell: style,
  fill: null,
  movable: false,
  pinned: false,
  configurable: false,
  filterable: true,
  sortable: true,
  formula: null,
}
const name = {
  ...base,
  uuid: '00000000-0000-0000-0000-000000000000',
  key: 'name',
  title: 'Наименование',
  pinned: true,
  operators: ['equals', 'contains', 'regex'],
}
const volume = {
  ...base,
  uuid: crypto.randomUUID(),
  key: 'volume',
  title: 'Объём',
  type: 'integer',
  editable: false,
  operators: ['gt', 'gte', 'lt', 'lte', 'equals'],
}
const options = ['А', 'Б'].map((label) => ({ uuid: crypto.randomUUID(), label }))
const zone = {
  ...base,
  uuid: crypto.randomUUID(),
  key: 'zone',
  title: 'Зона',
  type: 'dictionary',
  editable: false,
  multiple: false,
  options,
  operators: ['in', 'not_in'],
}
const columns = [name, volume, zone]
function makeRows(from: number, count: number) {
  return Array.from({ length: count }, (_, index) => {
    const uuid = crypto.randomUUID()
    return {
      uuid,
      values: { name: 'Средство ' + (from + index), volume: null, zone: null },
      endpoints: { name: '/api/cosmetics/rows/' + uuid },
      formula_issues: {},
    }
  })
}
const page = (rows: unknown[], total: number, offset = 0) => ({
  columns,
  rows,
  total,
  limit: 50,
  offset,
  formula_context: 'context',
})
function setup() {
  function Table() {
    const [columnUuids, setColumnUuids] = useState<string[]>()
    return <CosmeticsPage columnUuids={columnUuids} onColumnSelection={setColumnUuids} />
  }
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Table />
    </QueryClientProvider>,
  )
  return userEvent.setup()
}
const select = (label: string) => screen.getByLabelText(label)
afterEach(() => vi.unstubAllGlobals())

it('показывает управление выдачей справа от добавления колонки', async () => {
  server.use(http.get(api, () => HttpResponse.json(page(makeRows(1, 1), 1))))
  const user = setup()
  await screen.findByText('Средство 1')
  const buttons = screen
    .getAllByRole('button')
    .map((button) => button.textContent || button.ariaLabel)
  const start = buttons.indexOf('Добавить колонку')
  expect(buttons.slice(start + 1, start + 5)).toEqual([
    'Сортировка',
    'Фильтрация',
    'Колонки',
    'Сбросить фильтры и сортировку',
  ])
  for (const label of ['Сортировка', 'Фильтрация', 'Сбросить фильтры и сортировку']) {
    await user.hover(screen.getByRole('button', { name: label }))
    await waitFor(() =>
      expect(screen.getAllByRole('tooltip').some((tip) => tip.textContent === label)).toBe(true),
    )
  }
})

it('включает поля условия последовательно и сохраняет черновик при закрытии', async () => {
  const requests = vi.fn()
  server.use(
    http.get(api, ({ request }) => {
      requests(request.url)
      return HttpResponse.json(page(makeRows(1, 1), 1))
    }),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Фильтрация' }))
  const drawer = screen.getByRole('dialog', { name: 'Фильтрация' })
  expect(within(drawer).getByLabelText('Группа 1', { selector: 'section' })).toBeVisible()
  await user.click(within(drawer).getByText('Добавить условие'))
  expect(select('Логика условия 1.1')).toBeDisabled()
  expect(select('Колонка условия 1.1')).toBeEnabled()
  expect(select('Действие условия 1.1')).toBeDisabled()
  expect(select('Значение условия 1.1')).toBeDisabled()
  await user.selectOptions(select('Колонка условия 1.1'), 'Объём')
  expect(select('Действие условия 1.1')).toBeEnabled()
  expect(select('Значение условия 1.1')).toBeDisabled()
  await user.selectOptions(select('Действие условия 1.1'), 'больше или равно')
  await user.type(select('Значение условия 1.1'), '5')
  await user.click(within(drawer).getByText('Добавить условие'))
  expect(select('Логика условия 1.2')).toBeEnabled()
  expect(select('Колонка условия 1.2')).toBeDisabled()
  await user.selectOptions(select('Логика условия 1.2'), 'ИЛИ')
  expect(select('Колонка условия 1.2')).toBeEnabled()
  await user.selectOptions(select('Колонка условия 1.2'), 'Зона')
  await user.selectOptions(select('Действие условия 1.2'), 'не один из')
  expect(within(drawer).getByRole('checkbox', { name: 'Б' })).toBeEnabled()
  await user.selectOptions(select('Колонка условия 1.2'), 'Объём')
  expect(select('Действие условия 1.2')).toHaveValue('')
  expect(select('Значение условия 1.2')).toBeDisabled()
  await user.click(within(drawer).getByText('Добавить группу'))
  expect(select('Логика группы 2')).toBeEnabled()
  await user.keyboard('{Escape}')
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  await user.click(screen.getByRole('button', { name: 'Фильтрация' }))
  expect(select('Значение условия 1.1')).toHaveValue('5')
  expect(select('Логика условия 1.2')).toHaveValue('or')
  expect(select('Логика группы 2')).toBeInTheDocument()
  expect(requests).toHaveBeenCalledTimes(1)
})

it('применяет фильтр запросом с первой страницы и сбрасывает всё одной кнопкой', async () => {
  const bodies: unknown[] = []
  server.use(
    http.get(api, () => HttpResponse.json(page(makeRows(1, 3), 3))),
    http.post(api + '/query', async ({ request }) => {
      bodies.push(await request.json())
      return HttpResponse.json(page(makeRows(100, 1), 1))
    }),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Фильтрация' }))
  await user.click(screen.getByText('Добавить условие'))
  await user.click(screen.getByText('Применить'))
  expect(screen.getByRole('alert')).toHaveTextContent('Заполните колонку и действие')
  await user.selectOptions(select('Колонка условия 1.1'), 'Наименование')
  await user.selectOptions(select('Действие условия 1.1'), 'вхождение')
  await user.type(select('Значение условия 1.1'), 'ген')
  await user.click(screen.getByText('Применить'))
  expect(await screen.findByText('Средство 100')).toBeVisible()
  expect(bodies).toEqual([
    {
      filter: {
        groups: [
          {
            logic: null,
            conditions: [{ logic: null, column: name.uuid, operator: 'contains', value: 'ген' }],
          },
        ],
      },
      sort: [],
      pagination: { limit: 50, offset: 0 },
    },
  ])
  await user.click(screen.getByRole('button', { name: 'Сбросить фильтры и сортировку' }))
  expect(await screen.findByText('Средство 3')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Фильтрация' }))
  expect(screen.queryByLabelText('Колонка условия 1.1')).toBeNull()
})

it('собирает сортировку и не допускает повтор колонки', async () => {
  const bodies: { sort: unknown }[] = []
  server.use(
    http.get(api, () => HttpResponse.json(page(makeRows(1, 2), 2))),
    http.post(api + '/query', async ({ request }) => {
      bodies.push((await request.json()) as { sort: unknown })
      return HttpResponse.json(page(makeRows(10, 2), 2))
    }),
  )
  const user = setup()
  await user.click(await screen.findByRole('button', { name: 'Сортировка' }))
  const drawer = screen.getByRole('dialog', { name: 'Сортировка' })
  expect(within(drawer).queryByRole('table')).not.toBeInTheDocument()
  await user.click(within(drawer).getByText('Добавить'))
  expect(within(drawer).getByRole('columnheader', { name: 'Направление' })).toBeVisible()
  expect(within(drawer).getByRole('columnheader', { name: 'Колонка' })).toBeVisible()
  await user.click(within(drawer).getByText('Применить'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Выберите колонку')
  await user.selectOptions(select('Колонка 1'), 'Объём')
  await user.selectOptions(select('Направление 1'), 'Обратная')
  await user.click(within(drawer).getByText('Добавить'))
  expect(within(select('Колонка 2')).queryByRole('option', { name: 'Объём' })).toBeNull()
  await user.click(within(drawer).getByText('Очистить'))
  expect(within(drawer).queryByRole('table')).not.toBeInTheDocument()
  await user.click(within(drawer).getByText('Добавить'))
  await user.selectOptions(select('Колонка 1'), 'Объём')
  await user.selectOptions(select('Направление 1'), 'Обратная')
  await user.click(within(drawer).getByText('Применить'))
  await waitFor(() => expect(bodies).toHaveLength(1))
  expect(bodies[0]!.sort).toEqual([{ column: volume.uuid, direction: 'desc' }])
})

it('догружает страницы у конца таблицы без повторов и останавливается на total', async () => {
  let observe: () => void = () => {}
  class FakeObserver {
    constructor(callback: IntersectionObserverCallback) {
      observe = () =>
        callback([{ isIntersecting: true } as IntersectionObserverEntry], this as never)
    }
    observe() {}
    disconnect() {}
  }
  vi.stubGlobal('IntersectionObserver', FakeObserver)
  const offsets: string[] = []
  server.use(
    http.get(api, ({ request }) => {
      const offset = Number(new URL(request.url).searchParams.get('offset'))
      offsets.push(String(offset))
      return HttpResponse.json(page(makeRows(offset, offset === 100 ? 20 : 50), 120, offset))
    }),
  )
  setup()
  expect(await screen.findByText('Средство 49')).toBeVisible()
  observe()
  expect(await screen.findByText('Средство 99')).toBeVisible()
  observe()
  expect(await screen.findByText('Средство 119')).toBeVisible()
  await waitFor(() => expect(screen.getByLabelText('Всего средств 120')).toBeVisible())
  expect(screen.getAllByRole('row')).toHaveLength(121)
  expect(offsets).toEqual(['0', '50', '100'])
})

it('применяет колонки к первой странице и догрузке, отменяет черновик и восстанавливает полную таблицу', async () => {
  let nearEnd = () => {}
  class FakeObserver {
    constructor(callback: IntersectionObserverCallback) {
      nearEnd = () =>
        callback([{ isIntersecting: true } as IntersectionObserverEntry], this as never)
    }
    observe() {}
    disconnect() {}
  }
  vi.stubGlobal('IntersectionObserver', FakeObserver)
  const fullOffsets: number[] = []
  const selections: { column_uuids: string[]; pagination: { offset: number } }[] = []
  server.use(
    http.get(api, ({ request }) => {
      const offset = Number(new URL(request.url).searchParams.get('offset'))
      fullOffsets.push(offset)
      return HttpResponse.json(page(makeRows(offset, 50), 55, offset))
    }),
    http.post(api + '/query', async ({ request }) => {
      const body = (await request.json()) as (typeof selections)[number]
      selections.push(body)
      const { offset } = body.pagination
      const subset = makeRows(100 + offset, offset ? 5 : 50).map(({ values, ...row }) => ({
        ...row,
        values: { name: values.name },
      }))
      return HttpResponse.json({
        ...page(subset, 55, offset),
        visible_column_uuids: [name.uuid],
      })
    }),
  )
  const user = setup()
  await screen.findByText('Средство 49')
  const open = () => user.click(screen.getByRole('button', { name: 'Колонки' }))
  const dialog = () => within(screen.getByRole('dialog', { name: 'Колонки' }))
  const apply = () => user.click(dialog().getByRole('button', { name: 'Применить' }))
  const checkbox = (label: string) => dialog().getByRole('checkbox', { name: label })
  await open()
  expect(checkbox('Наименование')).toBeChecked()
  expect(checkbox('Наименование')).toBeDisabled()
  await user.click(checkbox('Объём'))
  await user.keyboard('{Escape}')
  expect(selections).toHaveLength(0)
  expect(screen.getByRole('columnheader', { name: 'Объём' })).toBeVisible()
  await open()
  expect(checkbox('Объём')).toBeChecked()
  await user.click(checkbox('Объём'))
  await user.click(checkbox('Зона'))
  await apply()
  await screen.findByText('Средство 149')
  expect(screen.getAllByRole('columnheader')).toHaveLength(1)
  act(nearEnd)
  await screen.findByText('Средство 154')
  expect(selections.map(({ pagination }) => pagination.offset)).toEqual([0, 50])
  await open()
  await apply()
  await waitFor(() =>
    expect(selections.map(({ pagination }) => pagination.offset)).toEqual([0, 50, 0]),
  )
  await waitFor(() => expect(screen.queryByText('Средство 154')).not.toBeInTheDocument())
  expect(selections.every(({ column_uuids }) => column_uuids.length === 0)).toBe(true)
  await open()
  await user.click(dialog().getByRole('button', { name: 'Выбрать все' }))
  await apply()
  expect(await screen.findByRole('columnheader', { name: 'Объём' })).toBeVisible()
  expect(fullOffsets).toEqual([0, 0])
})

it('собирает условия из черновика и проверяет логику и значения', () => {
  const dict = { ...zone } as never
  const cols = [
    name,
    volume,
    dict,
    { ...volume, uuid: crypto.randomUUID(), type: 'boolean', operators: ['is'] },
  ] as never[]
  const condition = (column: string, operator: string, value: string | string[], logic = '') =>
    ({ ...newCondition(), column, operator, value, logic }) as never
  const group = (logic: string, ...conditions: never[]) =>
    ({ ...newGroup(), logic, conditions }) as never
  expect(buildFilter([newGroup()], cols)).toEqual({ ok: true, value: [] })
  const bad = (draft: never[]) => expect(buildFilter(draft, cols)).toMatchObject({ ok: false })
  bad([group('', condition(volume.uuid, 'gt', '1.5'))])
  bad([group('', condition(volume.uuid, 'contains', '1'))])
  bad([group('', condition(zone.uuid, 'in', []))])
  bad([group('', condition(name.uuid, 'equals', 'a'), condition(name.uuid, 'equals', 'b'))])
  bad([
    group('', condition(name.uuid, 'equals', 'a')),
    group('', condition(name.uuid, 'equals', 'b')),
  ])
  expect(
    buildFilter(
      [
        group('', condition(volume.uuid, 'gt', '5')),
        group('or', condition(zone.uuid, 'not_in', [options[0]!.uuid])),
      ],
      cols,
    ),
  ).toMatchObject({ ok: true, value: [{ logic: null }, { logic: 'or' }] })
  expect(buildSort([{ id: '1', column: name.uuid, direction: 'asc' }], cols)).toMatchObject({
    ok: true,
  })
  expect(
    buildSort(
      [
        { id: '1', column: name.uuid, direction: 'asc' },
        { id: '2', column: name.uuid, direction: 'desc' },
      ],
      cols,
    ),
  ).toMatchObject({ ok: false })
})

it('показывает итоги только при фильтре и позволяет добавлять и удалять каждый итог', async () => {
  const bodies: { totals?: { column: string; function: string }[] }[] = []
  server.use(
    http.get(api, () => HttpResponse.json(page(makeRows(1, 3), 3))),
    http.post(api + '/query', async ({ request }) => {
      bodies.push((await request.json()) as (typeof bodies)[number])
      return HttpResponse.json({
        ...page(makeRows(100, 1), 1),
        totals: (bodies.at(-1)?.totals ?? []).map((rule) => ({
          ...rule,
          value: rule.function === 'sum' ? 40 : 20,
          issue: null,
        })),
      })
    }),
  )
  const user = setup()
  await screen.findByText('Средство 1')
  expect(screen.queryByRole('row', { name: 'Итоги по фильтру' })).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Фильтрация' }))
  await user.click(screen.getByText('Добавить условие'))
  await user.selectOptions(select('Колонка условия 1.1'), 'Наименование')
  await user.selectOptions(select('Действие условия 1.1'), 'вхождение')
  await user.type(select('Значение условия 1.1'), 'ген')
  await user.click(screen.getByText('Применить'))
  const totals = await screen.findByRole('row', { name: 'Итоги по фильтру' })
  expect(bodies[0]?.totals).toBeUndefined()
  const choice = within(totals).getByRole('button', { name: 'Итог Объём, Не выбрано' })
  await waitFor(() => expect(choice).toBeEnabled())
  await user.click(choice)
  expect(screen.queryByRole('menuitemradio', { name: 'Число «Да»' })).toBeNull()
  expect(screen.getByRole('menuitemradio', { name: 'Пустых' })).toBeVisible()
  await user.click(screen.getByRole('menuitemradio', { name: 'Сумма' }))
  expect(await within(totals).findByText('40')).toBeVisible()
  expect(bodies.at(-1)?.totals).toEqual([{ column: volume.uuid, function: 'sum' }])
  await user.click(within(totals).getByRole('button', { name: 'Добавить итог Объём' }))
  expect(screen.queryByRole('menuitemradio', { name: 'Сумма' })).not.toBeInTheDocument()
  await user.click(screen.getByRole('menuitemradio', { name: 'Среднее' }))
  expect(await within(totals).findByText('20')).toBeVisible()
  expect(bodies.at(-1)?.totals).toEqual([
    { column: volume.uuid, function: 'sum' },
    { column: volume.uuid, function: 'avg' },
  ])
  await user.click(within(totals).getByRole('button', { name: 'Итог Объём, Сумма, 40' }))
  await user.click(screen.getByRole('menuitemradio', { name: 'Не выбрано' }))
  await waitFor(() =>
    expect(bodies.at(-1)?.totals).toEqual([{ column: volume.uuid, function: 'avg' }]),
  )
  expect(within(totals).getByRole('button', { name: 'Итог Объём, Среднее, 20' })).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Сбросить фильтры и сортировку' }))
  await waitFor(() => expect(screen.queryByRole('row', { name: 'Итоги по фильтру' })).toBeNull())
})

it('не предлагает колонку с агрегатом в условиях фильтра', async () => {
  const share = {
    ...volume,
    uuid: crypto.randomUUID(),
    key: 'share',
    title: 'Доля',
    type: 'decimal',
    filterable: false,
    operators: [],
    formula: { expression: 'col("Объём") / sum(col("Объём"))', revision: 1 },
  }
  server.use(
    http.get(api, () =>
      HttpResponse.json({
        ...page(
          makeRows(1, 1).map((item) => ({ ...item, values: { ...item.values, share: null } })),
          1,
        ),
        columns: [name, volume, share],
      }),
    ),
  )
  const user = setup()
  await screen.findByText('Средство 1')
  await user.click(screen.getByRole('button', { name: 'Фильтрация' }))
  await user.click(screen.getByText('Добавить условие'))
  const options = within(select('Колонка условия 1.1')).getAllByRole('option')
  expect(options.map((option) => option.textContent)).not.toContain('Доля')
  expect(options.map((option) => option.textContent)).toContain('Объём')
})

it('ждёт секунду после последнего ввода и отменяет ожидающий поиск при сбросе', async () => {
  const get = vi.fn()
  const post = vi.fn()
  server.use(
    http.get(api, () => {
      get()
      return HttpResponse.json(page(makeRows(1, 1), 1))
    }),
    http.post(api + '/query', async ({ request }) => {
      post(await request.json())
      return HttpResponse.json(page(makeRows(2, 1), 1))
    }),
  )
  setup()
  await screen.findByText('Средство 1')
  const input = screen.getByRole('searchbox', { name: 'Поиск по наименованию' })
  vi.useFakeTimers()
  try {
    fireEvent.change(input, { target: { value: '^с' } })
    act(() => vi.advanceTimersByTime(500))
    fireEvent.change(input, { target: { value: '^средство' } })
    act(() => vi.advanceTimersByTime(999))
    expect(post).not.toHaveBeenCalled()
    act(() => vi.advanceTimersByTime(1))
  } finally {
    vi.useRealTimers()
  }
  await screen.findByText('Средство 2')
  expect(post).toHaveBeenCalledExactlyOnceWith(
    expect.objectContaining({ search: '^средство', pagination: { limit: 50, offset: 0 } }),
  )
  expect(screen.getByRole('row', { name: 'Итоги по фильтру' })).toBeVisible()

  vi.useFakeTimers()
  try {
    fireEvent.change(input, { target: { value: '^крем' } })
    fireEvent.click(screen.getByRole('button', { name: 'Сбросить фильтры и сортировку' }))
    act(() => vi.advanceTimersByTime(1000))
  } finally {
    vi.useRealTimers()
  }
  await waitFor(() => expect(get).toHaveBeenCalledTimes(2))
  expect(input).toHaveValue('')
  expect(post).toHaveBeenCalledTimes(1)
})

it('приглушает прежние строки, блокирует их правку и сохраняет выдачу при ошибке', async () => {
  let finish = () => {}
  const waiting = new Promise<void>((resolve) => {
    finish = resolve
  })
  const post = vi.fn()
  server.use(
    http.get(api, () => HttpResponse.json(page(makeRows(1, 1), 1))),
    http.post(api + '/query', async ({ request }) => {
      post(await request.json())
      await waiting
      return HttpResponse.json(
        { detail: 'Некорректное регулярное выражение поиска' },
        { status: 400 },
      )
    }),
  )
  setup()
  await screen.findByText('Средство 1')
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: '[' } })
  try {
    await waitFor(() => expect(post).toHaveBeenCalledTimes(1), { timeout: 3000 })
    expect(screen.getByRole('table')).toHaveAttribute('aria-busy', 'true')
    expect(screen.getByRole('status')).toHaveTextContent('Загрузка средств')
    expect(screen.getByRole('button', { name: 'Добавить средство' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Наименование, Средство 1' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Меню строки Средство 1' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Фильтрация' })).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Сортировка' })).toBeEnabled()
    expect(screen.getByRole('region', { name: 'Коллекция средств' })).toHaveAttribute(
      'tabindex',
      '0',
    )
  } finally {
    finish()
  }
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Некорректное регулярное выражение поиска',
  )
  expect(screen.getByRole('table')).toHaveAttribute('aria-busy', 'false')
  expect(screen.getByRole('button', { name: 'Наименование, Средство 1' })).toBeEnabled()
})

it('догружает страницы нового поиска и игнорирует поздний ответ старого', async () => {
  let observe = () => {}
  class FakeObserver {
    constructor(callback: IntersectionObserverCallback) {
      observe = () =>
        callback([{ isIntersecting: true } as IntersectionObserverEntry], this as never)
    }
    observe() {}
    disconnect() {}
  }
  vi.stubGlobal('IntersectionObserver', FakeObserver)
  let release = () => {}
  const delayed = new Promise<void>((resolve) => {
    release = resolve
  })
  let returned = false
  const requested = vi.fn()
  server.use(
    http.get(api, () => HttpResponse.json(page(makeRows(1, 1), 1))),
    http.post(api + '/query', async ({ request }) => {
      const { search, pagination } = (await request.json()) as {
        search: string
        pagination: { offset: number }
      }
      const { offset } = pagination
      requested(search, offset)
      if (search === 'старый') {
        await delayed
        returned = true
        return HttpResponse.json(page(makeRows(2, 1), 1))
      }
      return HttpResponse.json(page(makeRows(100 + offset, offset ? 1 : 50), 51, offset))
    }),
  )
  setup()
  await screen.findByText('Средство 1')
  const search = screen.getByRole('searchbox')
  function apply(value: string) {
    vi.useFakeTimers()
    try {
      fireEvent.change(search, { target: { value } })
      act(() => vi.advanceTimersByTime(1000))
    } finally {
      vi.useRealTimers()
    }
  }
  try {
    apply('старый')
    await waitFor(() => expect(requested).toHaveBeenCalledWith('старый', 0))
    apply('новый')
    await screen.findByText('Средство 149')
    observe()
    await screen.findByText('Средство 150')
  } finally {
    release()
  }
  await waitFor(() => expect(returned).toBe(true))
  expect(requested.mock.calls).toEqual([
    ['старый', 0],
    ['новый', 0],
    ['новый', 50],
  ])
  expect(screen.queryByText('Средство 2')).not.toBeInTheDocument()
  expect(screen.getByText('Средство 150')).toBeVisible()
})

it('восстанавливает пресет и сохраняет его копию без поиска и пагинации', async () => {
  const preset = {
    uuid: crypto.randomUUID(),
    name: 'Уход',
    filter: {
      groups: [
        {
          logic: null,
          conditions: [{ logic: null, column: volume.uuid, operator: 'gte', value: 5 }],
        },
      ],
    },
    sort: [{ column: zone.uuid, direction: 'desc' }],
    column_uuids: [zone.uuid, volume.uuid],
    totals: [{ column: volume.uuid, function: 'sum' }],
  }
  let listed = true
  const query = vi.fn()
  const create = vi.fn()
  const rename = vi.fn()
  const remove = vi.fn()
  server.use(
    http.get(api, () => HttpResponse.json(page(makeRows(1, 1), 1))),
    http.get(api + '/presets', () =>
      HttpResponse.json(listed ? [{ uuid: preset.uuid, name: preset.name }] : []),
    ),
    http.get(api + '/presets/' + preset.uuid, () => HttpResponse.json(preset)),
    http.post(api + '/presets', async ({ request }) => {
      create(await request.json())
      return HttpResponse.json({ uuid: crypto.randomUUID() })
    }),
    http.post(api + '/presets/' + preset.uuid, async ({ request }) => {
      const body = (await request.json()) as { name: string }
      rename(body)
      preset.name = body.name
      return new HttpResponse(null, { status: 204 })
    }),
    http.delete(api + '/presets/' + preset.uuid, () => {
      remove()
      listed = false
      return new HttpResponse(null, { status: 204 })
    }),
    http.post(api + '/query', async ({ request }) => {
      query(await request.json())
      return HttpResponse.json({
        ...page(makeRows(2, 1), 1),
        visible_column_uuids: [name.uuid, ...preset.column_uuids],
        totals: [{ ...preset.totals[0], value: 40, issue: null }],
      })
    }),
  )
  const user = setup()
  const button = (name: string) => screen.getByRole('button', { name })
  const picker = () => screen.getByRole('button', { name: /^Пресеты/ })
  await screen.findByText('Средство 1')
  const search = screen.getByRole('searchbox')
  await user.type(search, '^крем')
  await user.click(picker())
  await user.click(await screen.findByRole('button', { name: 'Уход' }))
  await screen.findByText('Средство 2')
  expect(search).toHaveValue('')
  expect(query).toHaveBeenCalledExactlyOnceWith({
    preset_id: preset.uuid,
    pagination: { limit: 50, offset: 0 },
  })
  expect(screen.getAllByRole('columnheader').map((header) => header.textContent)).toEqual([
    'Наименование',
    'Зона',
    'Объём',
  ])
  expect(button('Итог Объём, Сумма, 40')).toBeVisible()
  await user.click(button('Сортировка'))
  expect(screen.getByLabelText('Направление 1')).toHaveValue('desc')
  await user.keyboard('{Escape}')
  await user.click(button('Фильтрация'))
  expect(screen.getByLabelText('Значение условия 1.1')).toHaveValue('5')
  await user.clear(screen.getByLabelText('Значение условия 1.1'))
  await user.type(screen.getByLabelText('Значение условия 1.1'), '9')
  await user.click(button('Применить'))
  await waitFor(() =>
    expect(query).toHaveBeenLastCalledWith(
      expect.objectContaining({
        filter: {
          groups: [
            {
              logic: null,
              conditions: [{ logic: null, column: volume.uuid, operator: 'gte', value: 9 }],
            },
          ],
        },
      }),
    ),
  )
  expect(query.mock.lastCall?.[0]).not.toHaveProperty('preset_id')
  await user.type(search, 'новый поиск')
  await user.click(picker())
  await user.click(button('Сохранить пресет'))
  const nameInput = screen.getByRole('textbox', { name: 'Название' })
  await user.type(nameInput, 'уХоД')
  await user.click(button('Сохранить'))
  expect(await screen.findByRole('alert')).toHaveTextContent('уже существует')
  await user.clear(nameInput)
  await user.type(nameInput, '  Другая выборка  ')
  await user.click(button('Сохранить'))
  await waitFor(() => expect(create).toHaveBeenCalledTimes(1))
  expect(create.mock.lastCall?.[0]).toEqual({
    name: 'Другая выборка',
    filter: query.mock.calls[1]?.[0].filter,
    sort: preset.sort,
    column_uuids: [name.uuid, ...preset.column_uuids],
    totals: preset.totals,
  })
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())

  await user.click(picker())
  await user.click(button('Переименовать пресет Уход'))
  const renameInput = screen.getByRole('textbox', { name: 'Название' })
  await user.clear(renameInput)
  await user.type(renameInput, 'Утро')
  await user.click(button('Сохранить'))
  await waitFor(() => expect(rename).toHaveBeenCalledExactlyOnceWith({ name: 'Утро' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())

  await user.click(picker())
  await user.click(await screen.findByRole('button', { name: 'Удалить пресет Утро' }))
  await user.click(button('Отмена'))
  expect(remove).not.toHaveBeenCalled()
  await user.click(picker())
  await user.click(button('Удалить пресет Утро'))
  await user.click(button('Удалить'))
  await waitFor(() => expect(remove).toHaveBeenCalledTimes(1))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  await user.click(picker())
  await waitFor(() =>
    expect(screen.queryByRole('button', { name: 'Утро' })).not.toBeInTheDocument(),
  )
})
