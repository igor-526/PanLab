import { Link } from '@tanstack/react-router'
import { LogOut, UserRound, LockKeyhole, Palette, Plug } from 'lucide-react'
import { WorkspaceSelector } from '@/features/cosmetics'
import { useSession } from '@/features/auth'
import type { Profile } from '@/types/api/profile'
import { ThemePicker } from '@/ui/ThemePicker'
import { InstallApp } from '@/ui/InstallApp'
import { Button } from '@/ui/primitives/Button'
import { useProfile } from '../hooks/useProfile'
import { ProfileForm, PasswordForm } from '../ui/ProfileForms'

const panel = 'rounded-2xl border border-border bg-card p-5 sm:p-6'
const heading = 'mb-5 flex items-center gap-2.5 font-heading text-lg font-semibold'

function ProfileScreen({ profile }: { profile: Profile }) {
  const actions = useProfile(profile)
  return (
    <div className="mx-auto max-w-[816px] px-4 py-6 sm:px-8 sm:py-10">
      <h1 className="mb-6 font-heading text-3xl font-bold">Профиль</h1>
      <div className="grid gap-5">
        <section className={panel + ' md:hidden'}>
          <h2 className={heading}>Воркспейсы</h2>
          <WorkspaceSelector />
        </section>
        <section className={panel}>
          <h2 className={heading}>
            <UserRound size={20} />
            Личные данные
          </h2>
          <ProfileForm profile={profile} busy={actions.busy} onSave={actions.save} />
        </section>
        <section className={panel}>
          <h2 className={heading}>
            <LockKeyhole size={20} />
            Безопасность
          </h2>
          <PasswordForm busy={actions.busy} onSave={actions.change} />
        </section>
        <section className={panel}>
          <h2 className={heading}>
            <Palette size={20} />
            Оформление
          </h2>
          <ThemePicker />
        </section>
        <section className={panel}>
          <h2 className={heading}>
            <Plug size={20} />
            Интеграции
          </h2>
          <p className="mb-4">Токен и инструкции для подключения MCP-клиентов к вашей таблице.</p>
          <Link
            to="/integrations"
            className="inline-flex min-h-11 items-center rounded-[10px] bg-accent px-4 font-semibold hover:bg-accent/75 sm:min-h-10"
          >
            Интеграции
          </Link>
        </section>
        <div className="flex flex-wrap justify-between gap-4">
          <InstallApp />
          <Button variant="danger" disabled={actions.busy} onClick={actions.logout}>
            <LogOut />
            Выйти
          </Button>
        </div>
        {actions.logoutError && (
          <p role="alert" className="text-destructive">
            {actions.logoutError}
          </p>
        )}
      </div>
    </div>
  )
}

export function ProfilePage() {
  const { data } = useSession()
  return data ? <ProfileScreen profile={data} /> : null
}
