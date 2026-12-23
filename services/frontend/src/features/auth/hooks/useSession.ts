import { useQuery, useQueryClient } from '@tanstack/react-query'
import type { Profile } from '@/types/api/profile'
import {
  getSettings,
  loadSession,
  logout,
  withSession,
  login,
  registerAccount,
  type Registration,
} from '../services/auth'

const sessionKey = ['session']

export function useSession() {
  return useQuery({ queryKey: sessionKey, queryFn: loadSession, staleTime: Infinity, retry: false })
}

export function useSettings() {
  return useQuery({ queryKey: ['settings'], queryFn: getSettings, retry: false })
}

export function useSessionActions() {
  const client = useQueryClient()
  const setProfile = (data: Profile | null) => client.setQueryData(sessionKey, data)
  function expire() {
    client.removeQueries({ predicate: (query) => query.queryKey[0] !== sessionKey[0] })
    setProfile(null)
  }
  return {
    setProfile,
    run: <T>(action: () => Promise<T>) => withSession(action, expire),
    signOut: async () => {
      await logout()
      expire()
    },
  }
}

export function useAccountAccess(registering: boolean) {
  const { setProfile } = useSessionActions()
  const settings = useSettings()
  const enabled = settings.data?.registration_enabled ?? false
  const signup = registering && enabled
  async function submit(input: Registration) {
    const data = signup
      ? await registerAccount(input)
      : await login({ email: input.email, password: input.password })
    setProfile(data)
  }
  return { submit, settings, enabled, signup }
}
