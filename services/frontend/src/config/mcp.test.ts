import { expect, it } from 'vitest'
import { resolveMcpRoot } from './mcp'

const at = (protocol: string, hostname: string) => ({ protocol, hostname })

it('выбирает адрес MCP по настройке', () => {
  expect(resolveMcpRoot('', at('http:', 'localhost'))).toBe('http://localhost:8811')
  expect(resolveMcpRoot('auto', at('http:', '127.0.0.1'))).toBe('http://127.0.0.1:8811')
  expect(resolveMcpRoot('auto', at('https:', 'panlab.example.ru'))).toBe(
    'https://mcp.panlab.example.ru',
  )
  expect(resolveMcpRoot('auto', at('https:', 'mcp.panlab.example.ru'))).toBe(
    'https://mcp.panlab.example.ru',
  )
  expect(resolveMcpRoot('https://m.example.ru//', at('http:', 'localhost'))).toBe(
    'https://m.example.ru',
  )
})
