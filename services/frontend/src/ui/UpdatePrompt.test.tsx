import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { RegisterSWOptions } from 'virtual:pwa-register'
import { UpdatePrompt } from './UpdatePrompt'
import { UPDATE_CHECK_INTERVAL_MS, resetAppUpdateForTests } from './useAppUpdate'

// Реальный Service Worker в jsdom не запускается, поэтому виртуальный модуль подменён.
const pwa = vi.hoisted(() => ({
  options: undefined as RegisterSWOptions | undefined,
  updateServiceWorker: vi.fn<(reload?: boolean) => Promise<void>>(),
  registerSW: vi.fn(),
}))
vi.mock('virtual:pwa-register', () => ({ registerSW: pwa.registerSW }))

function renderPrompt() {
  return render(
    <>
      <main>Черновик формы</main>
      <UpdatePrompt />
    </>,
  )
}

const registration = { update: vi.fn<() => Promise<void>>() }

function connect() {
  act(() => pwa.options?.onRegisteredSW?.('/sw.js', registration as never))
}

beforeEach(() => {
  resetAppUpdateForTests()
  pwa.updateServiceWorker.mockReset().mockResolvedValue(undefined)
  registration.update.mockReset().mockResolvedValue(undefined)
  pwa.registerSW.mockReset().mockImplementation((options: RegisterSWOptions) => {
    pwa.options = options
    return pwa.updateServiceWorker
  })
})
afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('UpdatePrompt', () => {
  it('появляется только после onNeedRefresh и не трогает страницу', () => {
    renderPrompt()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
    expect(pwa.registerSW).toHaveBeenCalledOnce()
    act(() => pwa.options?.onNeedRefresh?.())
    expect(screen.getByRole('status')).toHaveTextContent('Доступна новая версия')
    expect(screen.getByText('Черновик формы')).toBeInTheDocument()
    expect(pwa.updateServiceWorker).not.toHaveBeenCalled()
  })

  it('«Обновить» вызывает updateServiceWorker один раз и блокирует кнопки', async () => {
    pwa.updateServiceWorker.mockReturnValue(new Promise(() => undefined))
    renderPrompt()
    act(() => pwa.options?.onNeedRefresh?.())
    const button = screen.getByRole('button', { name: 'Обновить' })
    await userEvent.click(button)
    expect(screen.getByRole('button', { name: 'Обновляем…' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Позже' })).toBeDisabled()
    await userEvent.click(screen.getByRole('button', { name: 'Обновляем…' }))
    expect(pwa.updateServiceWorker).toHaveBeenCalledExactlyOnceWith(true)
  })

  it('возвращает кнопку, если активация не удалась', async () => {
    pwa.updateServiceWorker.mockRejectedValue(new Error('fail'))
    renderPrompt()
    act(() => pwa.options?.onNeedRefresh?.())
    await userEvent.click(screen.getByRole('button', { name: 'Обновить' }))
    expect(await screen.findByRole('button', { name: 'Обновить' })).toBeEnabled()
  })

  it('«Позже» скрывает уведомление без обновления', async () => {
    renderPrompt()
    act(() => pwa.options?.onNeedRefresh?.())
    await userEvent.click(screen.getByRole('button', { name: 'Позже' }))
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
    expect(pwa.updateServiceWorker).not.toHaveBeenCalled()
  })

  it('проверяет обновления по таймеру и при возврате на вкладку', () => {
    vi.useFakeTimers()
    renderPrompt()
    connect()
    vi.advanceTimersByTime(UPDATE_CHECK_INTERVAL_MS)
    expect(registration.update).toHaveBeenCalledTimes(1)
    document.dispatchEvent(new Event('visibilitychange'))
    expect(registration.update).toHaveBeenCalledTimes(2)
  })

  it('пропускает проверку без сети и скрытой вкладки, ошибка update не ломает UI', async () => {
    vi.useFakeTimers()
    renderPrompt()
    connect()
    vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(false)
    vi.advanceTimersByTime(UPDATE_CHECK_INTERVAL_MS)
    expect(registration.update).not.toHaveBeenCalled()
    vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(true)
    vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden')
    document.dispatchEvent(new Event('visibilitychange'))
    expect(registration.update).not.toHaveBeenCalled()
    registration.update.mockRejectedValue(new Error('network'))
    vi.advanceTimersByTime(UPDATE_CHECK_INTERVAL_MS)
    await vi.advanceTimersByTimeAsync(0)
    expect(registration.update).toHaveBeenCalledTimes(1)
    expect(screen.getByText('Черновик формы')).toBeInTheDocument()
  })

  it('снимает таймеры при размонтировании', () => {
    vi.useFakeTimers()
    const view = renderPrompt()
    connect()
    view.unmount()
    vi.advanceTimersByTime(UPDATE_CHECK_INTERVAL_MS)
    expect(registration.update).not.toHaveBeenCalled()
  })
})
