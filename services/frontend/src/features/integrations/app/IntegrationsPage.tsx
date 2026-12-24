import { Link } from '@tanstack/react-router'
import { ArrowLeft, KeyRound, MessageSquare, Plug, ShieldAlert } from 'lucide-react'
import { mcpRoot } from '@/config/mcp'
import { Button } from '@/ui/primitives/Button'
import { useIntegrationToken } from '../hooks/useIntegrationToken'
import { Examples, Guides } from '../ui/Guides'
import { TokenPanel } from '../ui/TokenPanel'

const panel = 'rounded-2xl border border-border bg-card p-5 sm:p-6'
const heading = 'mb-5 flex items-center gap-2.5 font-heading text-lg font-semibold'

export function IntegrationsPage() {
  const token = useIntegrationToken()
  const { status } = token
  return (
    <div className="mx-auto max-w-[816px] px-4 py-6 sm:px-8 sm:py-10">
      <Link
        to="/profile"
        className="mb-4 inline-flex min-h-11 items-center gap-2 rounded-lg font-medium hover:underline"
      >
        <ArrowLeft aria-hidden size={18} />
        Профиль
      </Link>
      <h1 className="mb-6 font-heading text-3xl font-bold">Интеграции</h1>
      <div className="grid gap-5">
        <p role="note" className="flex gap-2.5 rounded-2xl border border-input bg-accent p-4">
          <ShieldAlert aria-hidden className="mt-0.5 shrink-0" size={20} />
          Ссылка подключения даёт полный доступ к чтению и изменению вашей таблицы. Не публикуйте её
          и не отправляйте другим людям.
        </p>
        <section className={panel}>
          <h2 className={heading}>
            <KeyRound aria-hidden size={20} />
            Токен MCP
          </h2>
          {status.isPending && <p role="status">Загрузка…</p>}
          {status.isError && (
            <div className="grid justify-items-start gap-3">
              <p role="alert" className="text-destructive">
                {status.error.message}
              </p>
              <Button variant="outline" onClick={() => void status.refetch()}>
                Повторить
              </Button>
            </div>
          )}
          {status.data && (
            <TokenPanel
              root={mcpRoot}
              status={status.data}
              issued={token.issued}
              busy={token.busy}
              onIssue={() => void token.issue()}
              onRevoke={() => void token.revoke()}
              onDismiss={token.dismiss}
            />
          )}
          {token.error && (
            <p role="alert" className="mt-4 text-destructive">
              {token.error}
            </p>
          )}
        </section>
        <section className={panel}>
          <h2 className={heading}>
            <Plug aria-hidden size={20} />
            Подключение клиента
          </h2>
          <Guides root={mcpRoot} token={token.issued?.token ?? null} />
        </section>
        <section className={panel}>
          <h2 className={heading}>
            <MessageSquare aria-hidden size={20} />
            Что можно попросить
          </h2>
          <Examples />
        </section>
      </div>
    </div>
  )
}
