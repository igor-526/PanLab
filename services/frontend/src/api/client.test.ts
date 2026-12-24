import { afterEach, describe, expect, it, vi } from 'vitest'
import { z } from 'zod'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
  vi.resetModules()
})

async function credentialsFor(base: string): Promise<RequestCredentials | undefined> {
  vi.stubEnv('VITE_API_BASE_URL', base)
  const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }))
  vi.stubGlobal('fetch', fetchMock)
  const { request } = await import('@/api/client')
  await request('/ping', z.object({}))
  const init = fetchMock.mock.calls[0]?.[1] as RequestInit | undefined
  return init?.credentials
}

describe('request credentials', () => {
  it('тот же origin: same-origin', async () => {
    expect(await credentialsFor('')).toBe('same-origin')
  })
  it('другой origin: include', async () => {
    expect(await credentialsFor('https://api.panlab.example.ru/api')).toBe('include')
  })
})
