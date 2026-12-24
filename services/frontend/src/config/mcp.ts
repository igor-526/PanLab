const localName = /^(localhost|\d+(\.\d+){3}|\[.*\])$/

/** Корень MCP по значению VITE_MCP_BASE_URL: пусто (локальный стенд), auto или явный URL. */
export function resolveMcpRoot(
  setting: string,
  location: Pick<Location, 'protocol' | 'hostname'>,
): string {
  const value = setting.trim()
  if (value !== '' && value !== 'auto') return value.replace(/\/+$/, '')
  const { hostname, protocol } = location
  const local = !hostname.includes('.') || localName.test(hostname)
  if (value === 'auto' && !local)
    return `${protocol}//${hostname.startsWith('mcp.') ? hostname : 'mcp.' + hostname}`
  return `${protocol}//${hostname}:8811`
}

export const mcpRoot = resolveMcpRoot(import.meta.env.VITE_MCP_BASE_URL ?? '', window.location)
