import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useSessionActions } from '@/features/auth'
import type { TokenIssued, TokenStatus } from '@/types/api/integrations'
import { getTokenStatus, issueToken, revokeToken } from '../services/integrations'

const statusKey = ['integration-token']
const message = (error: unknown) =>
  error instanceof Error ? error.message : 'Не удалось выполнить действие'

/**
 * Статус токена живёт в кэше запросов, открытое значение только в состоянии экрана:
 * оно исчезает при закрытии блока и размонтировании страницы.
 */
export function useIntegrationToken() {
  const { run } = useSessionActions()
  const client = useQueryClient()
  const status = useQuery({ queryKey: statusKey, queryFn: () => run(getTokenStatus), retry: false })
  const [issued, setIssued] = useState<TokenIssued | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function perform(operation: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await operation()
    } catch (failure) {
      setError(message(failure))
    } finally {
      setBusy(false)
    }
  }

  return {
    status,
    issued,
    busy,
    error,
    issue: () =>
      perform(async () => {
        const value = await run(issueToken)
        setIssued(value)
        client.setQueryData<TokenStatus>(statusKey, {
          exists: true,
          created_at: value.created_at,
          rotated_at: value.rotated_at,
        })
      }),
    revoke: () =>
      perform(async () => {
        await run(revokeToken)
        setIssued(null)
        client.setQueryData<TokenStatus>(statusKey, {
          exists: false,
          created_at: null,
          rotated_at: null,
        })
      }),
    dismiss: () => setIssued(null),
  }
}
