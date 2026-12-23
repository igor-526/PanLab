import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'
import type { Profile } from '@/types/api/profile'
import type { PasswordChange, PersonalData } from '../services/profile'

type Props<T> = { busy: boolean; onSave: (values: T) => Promise<void> }

const label = 'grid gap-1.5 font-medium'
const message = (error: unknown) =>
  error instanceof Error ? error.message : 'Не удалось сохранить изменения'

export function ProfileForm({ profile, busy, onSave }: Props<PersonalData> & { profile: Profile }) {
  const {
    control,
    register,
    handleSubmit,
    setError,
    formState: { isDirty, errors, isSubmitSuccessful },
  } = useForm<PersonalData>({
    values: {
      first_name: profile.first_name,
      last_name: profile.last_name,
      middle_name: profile.middle_name ?? '',
      email: profile.email,
      current_password: '',
    },
    resetOptions: { keepIsSubmitSuccessful: true },
  })
  const email = useWatch({ control, name: 'email' })
  const submit = handleSubmit(async (values) => {
    try {
      await onSave(values)
    } catch (error) {
      setError('root', { message: message(error) })
    }
  })
  return (
    <form onSubmit={submit} className="grid gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className={label}>
          Имя
          <Input {...register('first_name')} autoComplete="given-name" required maxLength={100} />
        </label>
        <label className={label}>
          Фамилия
          <Input {...register('last_name')} autoComplete="family-name" required maxLength={100} />
        </label>
        <label className={label}>
          Отчество
          <Input
            {...register('middle_name')}
            autoComplete="additional-name"
            placeholder="Необязательно"
            maxLength={100}
          />
        </label>
        <label className={label}>
          Электронная почта
          <Input type="email" {...register('email')} autoComplete="email" required />
        </label>
      </div>
      {email.trim().toLowerCase() !== profile.email && (
        <label className={label}>
          Текущий пароль для смены почты
          <Input
            {...register('current_password', { shouldUnregister: true })}
            type="password"
            required
            autoComplete="current-password"
            maxLength={128}
          />
        </label>
      )}
      {errors.root && (
        <p role="alert" className="text-destructive">
          {errors.root.message}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" disabled={busy || !isDirty}>
          Сохранить изменения
        </Button>
        {isSubmitSuccessful && !isDirty && (
          <p role="status" className="text-success">
            Изменения сохранены
          </p>
        )}
      </div>
    </form>
  )
}

export function PasswordForm({ busy, onSave }: Props<PasswordChange>) {
  const [saved, setSaved] = useState(false)
  const {
    register,
    handleSubmit,
    setError,
    reset,
    formState: { isDirty, errors },
  } = useForm<PasswordChange>({ defaultValues: { current_password: '', new_password: '' } })
  const submit = handleSubmit(async (values) => {
    try {
      await onSave(values)
      reset()
      setSaved(true)
    } catch (error) {
      setError('root', { message: message(error) })
    }
  })
  return (
    <form onChange={() => setSaved(false)} onSubmit={submit} className="grid gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className={label}>
          Текущий пароль
          <Input
            type="password"
            {...register('current_password')}
            autoComplete="current-password"
            required
            maxLength={128}
          />
        </label>
        <label className={label}>
          Новый пароль
          <Input
            type="password"
            {...register('new_password')}
            autoComplete="new-password"
            placeholder="От 8 символов"
            required
            minLength={8}
            maxLength={128}
          />
        </label>
      </div>
      {errors.root && (
        <p role="alert" className="text-destructive">
          {errors.root.message}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <Button variant="outline" type="submit" disabled={busy}>
          Изменить пароль
        </Button>
        {saved && !isDirty && (
          <p role="status" className="text-success">
            Пароль изменён
          </p>
        )}
      </div>
    </form>
  )
}
