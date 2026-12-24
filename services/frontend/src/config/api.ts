const localName = /^(localhost|\d+(\.\d+){3}|\[.*\])$/

/** Корень API по значению VITE_API_BASE_URL: пусто, auto или явный URL. */
export function resolveApiRoot(
  setting: string,
  location: Pick<Location, 'protocol' | 'hostname'>,
): string {
  const value = setting.trim()
  if (value === '') return '/api'
  if (value !== 'auto') return `${value.replace(/\/+$/, '')}`
  const { hostname, protocol } = location
  if (!hostname.includes('.') || localName.test(hostname)) return '/api'
  const apiHost = hostname.startsWith('api.') ? hostname : `api.${hostname}`
  return `${protocol}//${apiHost}/api`
}

export const apiRoot = resolveApiRoot(import.meta.env.VITE_API_BASE_URL ?? '', window.location)
