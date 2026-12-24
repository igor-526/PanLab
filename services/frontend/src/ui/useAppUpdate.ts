import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import { registerSW } from 'virtual:pwa-register'

/** Как часто открытое приложение спрашивает сервер о новой сборке. */
export const UPDATE_CHECK_INTERVAL_MS = 60 * 60 * 1000

type Snapshot = { needRefresh: boolean; registration: ServiceWorkerRegistration | undefined }

let snapshot: Snapshot = { needRefresh: false, registration: undefined }
let applyUpdate: ((reloadPage?: boolean) => Promise<void>) | undefined
const listeners = new Set<() => void>()

function publish(next: Partial<Snapshot>) {
  snapshot = { ...snapshot, ...next }
  listeners.forEach((listener) => listener())
}

/** Регистрация одна на загрузку страницы: повторный вызов (StrictMode) не создаёт второй worker. */
function ensureRegistered() {
  if (applyUpdate) return
  applyUpdate = registerSW({
    immediate: true,
    onNeedRefresh: () => publish({ needRefresh: true }),
    onRegisteredSW: (_url, registration) => publish({ registration }),
  })
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** Только для тестов: сбрасывает модульное состояние регистрации. */
export function resetAppUpdateForTests() {
  snapshot = { needRefresh: false, registration: undefined }
  applyUpdate = undefined
}

/**
 * Состояние обновления оболочки. Новый worker остаётся в ожидании, пока пользователь
 * не подтвердит: `updateServiceWorker(true)` активирует его, а библиотека один раз
 * перезагружает страницу по `controllerchange`.
 */
export function useAppUpdate() {
  const { needRefresh, registration } = useSyncExternalStore(subscribe, () => snapshot)
  const [dismissed, setDismissed] = useState(false)
  const [applying, setApplying] = useState(false)

  useEffect(() => {
    ensureRegistered()
  }, [])

  useEffect(() => {
    if (!registration) return
    const check = () => {
      if (navigator.onLine === false) return
      // Сбой сети при проверке не должен ломать интерфейс: повторим по следующему триггеру.
      registration.update().catch(() => undefined)
    }
    const onVisibility = () => {
      if (document.visibilityState === 'visible') check()
    }
    const timer = setInterval(check, UPDATE_CHECK_INTERVAL_MS)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [registration])

  const apply = useCallback(() => {
    if (applying || !applyUpdate) return
    setApplying(true)
    applyUpdate(true).catch(() => setApplying(false))
  }, [applying])

  const later = useCallback(() => setDismissed(true), [])

  return { visible: needRefresh && !dismissed, applying, apply, later }
}
