import { useState } from 'react'
import { useSessionActions } from '@/features/auth'
import type { Profile } from '@/types/api/profile'
import {
  changePassword,
  updateProfile,
  type PasswordChange,
  type PersonalData,
} from '../services/profile'

export function useProfile(profile: Profile) {
  const { setProfile, signOut, run } = useSessionActions()
  const [busy, setBusy] = useState(false)
  const [logoutError, setLogoutError] = useState('')
  async function perform(operation: () => Promise<void>) {
    setBusy(true)
    try {
      await operation()
    } finally {
      setBusy(false)
    }
  }

  return {
    busy,
    logoutError,
    save: (input: PersonalData) =>
      perform(async () => {
        const updated = await run(() => updateProfile(profile, input))
        setProfile(updated)
      }),
    change: (input: PasswordChange) => perform(() => run(() => changePassword(input))),
    logout: () =>
      perform(async () => {
        setLogoutError('')
        try {
          await signOut()
        } catch (error) {
          setLogoutError(error instanceof Error ? error.message : 'Не удалось выйти')
        }
      }),
  }
}
