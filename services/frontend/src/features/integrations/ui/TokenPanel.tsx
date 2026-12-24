import { KeyRound, RefreshCw, Trash2, X } from 'lucide-react'
import type { TokenIssued, TokenStatus } from '@/types/api/integrations'
import { Button } from '@/ui/primitives/Button'
import { formatDateTime } from '@/lib/dateTime'
import { MASKED_TOKEN, linkUrl } from '../services/guides'
import { ConfirmDialog } from './ConfirmDialog'
import { CopyField } from './CopyField'

type Props = {
  root: string
  status: TokenStatus
  issued: TokenIssued | null
  busy: boolean
  onIssue: () => void
  onRevoke: () => void
  onDismiss: () => void
}

const consequence = 'Прежняя ссылка подключения сразу перестанет работать у всех клиентов.'

export function TokenPanel({ root, status, issued, busy, onIssue, onRevoke, onDismiss }: Props) {
  if (issued)
    return (
      <div className="grid gap-4">
        <p role="alert" className="rounded-[10px] border border-input bg-accent p-3 font-medium">
          Сохраните значения сейчас. После закрытия этого блока токен больше не покажется.
        </p>
        <CopyField label="Ссылка подключения" value={linkUrl(root, issued.token)} />
        <CopyField label="Токен" value={issued.token} />
        <Button className="justify-self-start" variant="secondary" onClick={onDismiss}>
          <X />
          Закрыть
        </Button>
      </div>
    )
  if (!status.exists)
    return (
      <div className="grid justify-items-start gap-3">
        <p>Токена нет. Создайте его, чтобы подключить MCP-клиент к своей таблице.</p>
        <Button disabled={busy} onClick={onIssue}>
          <KeyRound />
          Создать токен
        </Button>
      </div>
    )
  const when = status.rotated_at ?? status.created_at
  return (
    <div className="grid gap-4">
      <p>
        {status.rotated_at ? 'Перевыпущен: ' : 'Выпущен: '}
        <time dateTime={when ?? undefined}>{when ? formatDateTime('datetime', when) : ''}</time>
      </p>
      <div className="grid gap-1.5">
        <span className="font-medium">Ссылка подключения</span>
        <code className="overflow-x-auto rounded-[10px] border border-input bg-muted p-3 text-sm whitespace-nowrap">
          {linkUrl(root, MASKED_TOKEN)}
        </code>
      </div>
      <div className="flex flex-wrap gap-2">
        <ConfirmDialog
          trigger={
            <Button variant="outline" disabled={busy}>
              <RefreshCw />
              Перевыпустить
            </Button>
          }
          title="Перевыпустить токен?"
          description={consequence + ' Новая ссылка будет показана один раз.'}
          action="Перевыпустить"
          onConfirm={onIssue}
        />
        <ConfirmDialog
          trigger={
            <Button variant="danger" disabled={busy}>
              <Trash2 />
              Отозвать
            </Button>
          }
          title="Отозвать токен?"
          description={consequence + ' Чтобы подключиться снова, потребуется создать новый токен.'}
          action="Отозвать"
          onConfirm={onRevoke}
        />
      </div>
    </div>
  )
}
