import { z } from 'zod'
import { request } from '@/api/client'
import { profileSchema, type Profile } from '@/types/api/profile'

export type PersonalData = Pick<Profile, 'first_name' | 'last_name' | 'email'> & {
  middle_name: string
  current_password: string
}
export type PasswordChange = { current_password: string; new_password: string }

export function updateProfile(profile: Profile, input: PersonalData) {
  const changes: Partial<PersonalData> = {}
  for (const field of ['first_name', 'last_name'] as const) {
    const value = input[field].trim()
    if (value !== profile[field]) changes[field] = value
  }
  const email = input.email.trim().toLowerCase()
  if (email !== profile.email) {
    changes.email = email
    changes.current_password = input.current_password
  }
  const middle = input.middle_name.trim() || null
  if (!Object.keys(changes).length && middle === profile.middle_name)
    throw new Error('Нет изменений для сохранения')
  return request(
    '/auth/me',
    profileSchema,
    middle === profile.middle_name ? changes : { ...changes, middle_name: middle },
  )
}

export function changePassword(input: PasswordChange) {
  return request('/auth/change-password', z.undefined(), input)
}
