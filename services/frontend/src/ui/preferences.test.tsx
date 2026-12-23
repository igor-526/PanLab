import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it, vi } from 'vitest'
import { InstallApp } from './InstallApp'
import { ThemePicker } from './ThemePicker'

it('запоминает выбор и позволяет вернуться к системной теме', async () => {
  const user = userEvent.setup()
  render(<ThemePicker />)
  const system = screen.getByRole('radio', { name: 'Системная' })
  expect(system).toBeChecked()
  await user.click(screen.getByRole('radio', { name: 'Тёмная' }))
  expect(document.documentElement).toHaveAttribute('data-theme', 'dark')
  expect(localStorage.getItem('panlab.theme')).toBe('dark')
  await user.click(system)
  expect(system).toBeChecked()
  expect(localStorage.getItem('panlab.theme')).toBe('system')
})

it('сохраняет событие до открытия профиля и вызывает диалог установки один раз', async () => {
  const prompt = vi.fn(async () => ({ outcome: 'accepted' }))
  function offerInstall() {
    const event = Object.assign(new Event('beforeinstallprompt', { cancelable: true }), { prompt })
    window.dispatchEvent(event)
    expect(event.defaultPrevented).toBe(true)
  }
  offerInstall()
  render(<InstallApp />)
  await userEvent.click(screen.getByRole('button', { name: 'Установить PanLab' }))
  expect(prompt).toHaveBeenCalledTimes(1)
  expect(screen.queryByRole('button')).toBeNull()
  act(() => {
    window.dispatchEvent(new Event('appinstalled'))
    offerInstall()
  })
  expect(screen.queryByRole('button')).toBeNull()
})
