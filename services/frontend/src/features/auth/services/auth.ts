import { z } from 'zod'
import { ApiError, request } from '@/api/client'
import { profileSchema } from '@/types/api/profile'

const settingsSchema = z.object({ registration_enabled: z.boolean() })

export type Credentials = { email: string; password: string }
export type Registration = Credentials & { first_name: string; last_name: string }

export const getSettings = () => request('/auth/settings', settingsSchema)
export const login = (input: Credentials) => request('/auth/login', profileSchema, input)
export const registerAccount = (input: Registration) =>
  request('/auth/register', profileSchema, input)
export const logout = () => request('/auth/logout', z.undefined(), {})
const getProfile = () => request('/auth/me', profileSchema)

const unauthorized = (error: unknown) => error instanceof ApiError && error.status === 401

let refreshing: Promise<undefined> | undefined
function refresh() {
  refreshing ??= request('/auth/refresh', z.undefined(), {}).finally(() => {
    refreshing = undefined
  })
  return refreshing
}

export async function loadSession() {
  try {
    return await getProfile()
  } catch (error) {
    if (!unauthorized(error)) throw error
  }
  try {
    await refresh()
    return await getProfile()
  } catch (error) {
    if (unauthorized(error)) return null
    throw error
  }
}

// 401 при изменении данных может означать неверный текущий пароль.
export async function withSession<T>(operation: () => Promise<T>, expire: () => void) {
  try {
    return await operation()
  } catch (error) {
    if (!unauthorized(error)) throw error
    try {
      await getProfile()
    } catch (probe) {
      if (!unauthorized(probe)) throw probe
      try {
        await refresh()
      } catch (failure) {
        if (unauthorized(failure)) expire()
        throw failure
      }
      return operation()
    }
    throw error
  }
}
