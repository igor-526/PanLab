import { z } from 'zod'
import { apiRoot } from '@/config/api'

export class ApiError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

const errorResponse = z.object({ detail: z.string().min(1) })

export async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  body?: object,
  method: 'GET' | 'POST' | 'DELETE' = body ? 'POST' : 'GET',
  signal?: AbortSignal,
): Promise<T> {
  let response: Response
  try {
    const url = new URL(apiRoot + path, window.location.origin)
    response = await fetch(url, {
      credentials: url.origin === window.location.origin ? 'same-origin' : 'include',
      cache: 'no-store',
      method,
      signal,
      ...(body && {
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }),
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ApiError(
      0,
      'Не удалось подключиться к серверу. Проверьте соединение и повторите попытку.',
    )
  }
  const value: unknown =
    response.status === 204 ? undefined : await response.json().catch(() => null)
  if (response.status === 400 || response.status === 401 || response.status === 404) {
    const error = errorResponse.safeParse(value)
    if (error.success) throw new ApiError(response.status, error.data.detail)
  }
  if (response.status === 200 || response.status === 204) {
    const result = schema.safeParse(value)
    if (result.success) return result.data
  }
  throw new ApiError(0, 'Получен неожиданный ответ сервера. Повторите попытку позже.')
}
