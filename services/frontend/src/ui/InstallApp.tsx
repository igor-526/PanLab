import { useState, useSyncExternalStore } from 'react'
import { Download, Share } from 'lucide-react'
import { installAction, requestInstall, subscribe } from './preferences'
import { Button } from './primitives/Button'

export function InstallApp() {
  const action = useSyncExternalStore(subscribe, installAction)
  const [failed, setFailed] = useState(false)
  if (action === 'ios') {
    return (
      <p className="text-sm text-muted-foreground">
        Чтобы установить PanLab, откройте сайт в Safari, нажмите{' '}
        <Share className="inline" aria-hidden size={16} /> «Поделиться», затем «На экран „Домой“».
      </p>
    )
  }
  if (!action)
    return failed ? (
      <p role="alert">
        Не удалось открыть установку. Попробуйте установить PanLab через меню браузера.
      </p>
    ) : null
  return (
    <Button
      type="button"
      variant="outline"
      onClick={() => {
        setFailed(false)
        void requestInstall().catch(() => setFailed(true))
      }}
    >
      <Download aria-hidden />
      Установить PanLab
    </Button>
  )
}
