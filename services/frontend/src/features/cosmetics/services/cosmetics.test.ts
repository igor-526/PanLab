import { afterEach, expect, it, vi } from 'vitest'

const uuid = '3e6d634c-c23c-40bf-bf08-5536cf1df0dd'
const row = '01a2a930-21eb-7677-91b3-26e9e3ddb9de'
const option = '01a2a92f-a82c-75de-adc2-2ecadb7e11d5'
const header = { hint: '', align: 'left', bold: false, italic: false, underline: false }
const base = { header, cell: header, fill: null, filterable: true, sortable: true, formula: null }
const payload = {
  columns: [
    {
      ...base,
      title: 'Наименование',
      type: 'text',
      editable: true,
      multiple: null,
      uuid: '00000000-0000-0000-0000-000000000000',
      key: 'name',
      pinned: true,
      movable: false,
      configurable: false,
      operators: ['equals'],
      options: null,
    },
    {
      ...base,
      title: 'Бренд',
      type: 'dictionary',
      editable: true,
      multiple: false,
      uuid,
      key: 'brend',
      pinned: false,
      movable: true,
      configurable: true,
      operators: ['in'],
      options: [{ label: 'Dior', uuid: option }],
    },
  ],
  rows: [
    {
      uuid: row,
      values: { name: 'Dior', brend: [option] },
      endpoints: {
        name: '/api/cosmetics/rows/' + row,
        brend: '/api/cosmetics/rows/' + row + '/cells/' + uuid,
      },
      formula_issues: {},
    },
  ],
  total: 1,
  limit: 50,
  offset: 0,
  formula_context: 'context',
}

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
  vi.resetModules()
})

it.each(['', 'https://api.example.com/api'])(
  'принимает относительные endpoints при VITE_API_BASE_URL=%j',
  async (base) => {
    vi.stubEnv('VITE_API_BASE_URL', base)
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify(payload), { status: 200 }))
    const { readTable } = await import('./cosmetics')
    await expect(readTable()).resolves.toMatchObject({ total: 1 })
  },
)
