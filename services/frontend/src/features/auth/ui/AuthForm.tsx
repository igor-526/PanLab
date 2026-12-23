import { useForm } from 'react-hook-form'
import { ArrowRight } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'
import { Logo } from '@/ui/Logo'
import type { Registration } from '../services/auth'

type Props = {
  registering: boolean
  unavailable: boolean
  onSwitch?: () => void
  onSubmit: (data: Registration) => Promise<void>
  settingsError?: () => void
}

export function AuthForm({ registering, onSubmit, onSwitch, settingsError, unavailable }: Props) {
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Registration>()
  const submit = handleSubmit(async (data) => {
    try {
      await onSubmit(data)
    } catch (error) {
      setError('root', {
        message: error instanceof Error ? error.message : 'Не удалось выполнить запрос',
      })
    }
  })
  return (
    <main className="grid min-h-dvh place-items-center px-4 py-10">
      <div className="w-full max-w-[440px]">
        <Logo className="mx-auto mb-8 w-40" />
        <section className="rounded-2xl border border-border bg-card p-6 shadow-sm sm:p-9">
          <h1 className="mb-6 text-center font-heading text-2xl font-semibold">
            {registering ? 'Создать аккаунт' : 'Вход в PanLab'}
          </h1>
          {unavailable && (
            <p role="status" className="mb-4 text-muted-foreground">
              Регистрация сейчас недоступна
            </p>
          )}
          <form className="grid gap-4" onSubmit={submit}>
            {registering && (
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="grid gap-1.5 font-medium">
                  Имя
                  <Input
                    {...register('first_name')}
                    required
                    autoComplete="given-name"
                    maxLength={100}
                  />
                </label>
                <label className="grid gap-1.5 font-medium">
                  Фамилия
                  <Input
                    {...register('last_name')}
                    required
                    autoComplete="family-name"
                    maxLength={100}
                  />
                </label>
              </div>
            )}
            <label className="grid gap-1.5 font-medium">
              Электронная почта
              <Input
                type="email"
                autoComplete="username"
                placeholder="name@example.com"
                {...register('email')}
                required
              />
            </label>
            <label className="grid gap-1.5 font-medium">
              Пароль
              <Input
                type="password"
                {...register('password')}
                autoComplete={registering ? 'new-password' : 'current-password'}
                required
                maxLength={128}
                minLength={registering ? 8 : undefined}
              />
              {registering && (
                <span className="text-xs font-normal text-muted-foreground">
                  От 8 до 128 символов
                </span>
              )}
            </label>
            {errors.root && (
              <p role="alert" className="text-destructive">
                {errors.root.message}
              </p>
            )}
            <Button className="mt-2 w-full" type="submit" disabled={isSubmitting}>
              {registering ? 'Создать аккаунт' : 'Войти'} <ArrowRight size={18} />
            </Button>
          </form>
          {onSwitch && (
            <p className="mt-6 text-center text-muted-foreground">
              {registering ? 'Уже есть аккаунт?' : 'Нет аккаунта?'}{' '}
              <button
                className="cursor-pointer font-semibold text-foreground underline-offset-4 hover:underline"
                type="button"
                onClick={onSwitch}
              >
                {registering ? 'Войти' : 'Зарегистрироваться'}
              </button>
            </p>
          )}
          {settingsError && (
            <p className="mt-5 text-muted-foreground" role="alert">
              Не удалось проверить доступность регистрации.{' '}
              <button onClick={settingsError} className="underline">
                Повторить
              </button>
            </p>
          )}
        </section>
      </div>
    </main>
  )
}
