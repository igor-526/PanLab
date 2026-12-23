export type Appearance = 'system' | 'light' | 'dark'
const key = 'panlab.theme'
const systemDark = window.matchMedia?.('(prefers-color-scheme: dark)')

function readTheme(): Appearance {
  try {
    const saved = localStorage.getItem(key)
    if (saved === 'light' || saved === 'dark') return saved
  } catch {
    // Приватный режим может запрещать даже чтение.
  }
  return 'system'
}

let appearance = readTheme()
function applyTheme() {
  const theme = appearance === 'system' ? (systemDark?.matches ? 'dark' : 'light') : appearance
  const root = document.documentElement
  root.dataset.theme = theme
  root.style.colorScheme = theme
  const color = getComputedStyle(root).getPropertyValue('--background').trim()
  if (color) document.querySelector('meta[name="theme-color"]')?.setAttribute('content', color)
}
applyTheme()
systemDark?.addEventListener('change', applyTheme)

const events = new EventTarget()
export function subscribe(listener: () => void) {
  events.addEventListener('change', listener)
  return () => events.removeEventListener('change', listener)
}

export function currentTheme() {
  return appearance
}

export function chooseTheme(theme: Appearance) {
  appearance = theme
  applyTheme()
  events.dispatchEvent(new Event('change'))
  try {
    localStorage.setItem(key, theme)
  } catch {
    // При запрете записи выбор действует до перезагрузки страницы.
  }
}

type InstallPrompt = Event & { prompt(): Promise<unknown> }
let installPrompt: InstallPrompt | null = null
const standalone = window.matchMedia?.('(display-mode: standalone)')
let installed = Boolean((navigator as Navigator & { standalone?: boolean }).standalone)
const ios =
  /iPhone|iPad|iPod/.test(navigator.userAgent) ||
  (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)

export function installAction() {
  if (installed || standalone?.matches) return null
  if (installPrompt) return installPrompt
  return ios && window.isSecureContext ? 'ios' : null
}

function setPrompt(prompt: InstallPrompt | null) {
  installPrompt = prompt
  events.dispatchEvent(new Event('change'))
}

// Событие может прийти ещё на экране входа, до первого открытия профиля.
window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault()
  setPrompt(event as InstallPrompt)
})
window.addEventListener('appinstalled', () => {
  installed = true
  setPrompt(null)
})
standalone?.addEventListener('change', () => events.dispatchEvent(new Event('change')))

export async function requestInstall() {
  const prompt = installPrompt
  setPrompt(null)
  await prompt?.prompt()
}
