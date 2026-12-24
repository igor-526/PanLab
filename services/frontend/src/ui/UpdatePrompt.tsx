import { Button } from './primitives/Button'
import { useAppUpdate } from './useAppUpdate'

/** Уведомление о новой версии. Обновление и перезагрузка происходят только по кнопке. */
export function UpdatePrompt() {
  const { visible, applying, apply, later } = useAppUpdate()
  if (!visible) return null
  return (
    <div
      role="status"
      className="fixed right-[max(0.75rem,env(safe-area-inset-right))] bottom-[calc(4rem+env(safe-area-inset-bottom)+0.75rem)] left-[max(0.75rem,env(safe-area-inset-left))] z-50 flex flex-col gap-3 rounded-[10px] border border-border bg-card p-4 text-foreground shadow-lg md:bottom-4 md:left-auto md:w-96"
    >
      <div>
        <p className="font-semibold">Доступна новая версия</p>
        <p className="text-sm text-muted-foreground">
          Обновите PanLab, чтобы получить последние изменения. Страница перезагрузится.
        </p>
      </div>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" onClick={later} disabled={applying}>
          Позже
        </Button>
        <Button type="button" onClick={apply} disabled={applying}>
          {applying ? 'Обновляем…' : 'Обновить'}
        </Button>
      </div>
    </div>
  )
}
