import { useAccountAccess } from '../hooks/useSession'
import { AuthForm } from '../ui/AuthForm'

export function AuthPage({
  registering,
  onSwitch,
}: {
  registering: boolean
  onSwitch: () => void
}) {
  const { submit, settings, enabled, signup } = useAccountAccess(registering)
  if (registering && settings.isPending)
    return (
      <p role="status" className="p-8 text-center">
        Загрузка…
      </p>
    )
  return (
    <AuthForm
      key={String(signup)}
      registering={signup}
      onSubmit={submit}
      onSwitch={enabled ? onSwitch : undefined}
      settingsError={settings.isError ? () => void settings.refetch() : undefined}
      unavailable={registering && !enabled && !settings.isError}
    />
  )
}
