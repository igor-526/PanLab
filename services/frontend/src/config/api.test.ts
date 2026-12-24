import { describe, expect, it } from 'vitest'
import { resolveApiRoot } from '@/config/api'

const at = (hostname: string, protocol = 'https:') => ({ hostname, protocol })

describe('resolveApiRoot', () => {
  it('пусто: относительный /api', () => {
    expect(resolveApiRoot('', at('panlab.example.ru'))).toBe('/api')
  })
  it('auto: поддомен api', () => {
    expect(resolveApiRoot('auto', at('panlab.example.ru'))).toBe(
      'https://api.panlab.example.ru/api',
    )
  })
  it('auto: api. не дублируется', () => {
    expect(resolveApiRoot('auto', at('api.panlab.example.ru'))).toBe(
      'https://api.panlab.example.ru/api',
    )
  })
  it('auto: localhost, IP и имя без точки остаются относительными', () => {
    for (const host of ['localhost', '127.0.0.1', '192.168.1.5', '[::1]', 'panlab'])
      expect(resolveApiRoot('auto', at(host, 'http:'))).toBe('/api')
  })
  it('явный URL без завершающего слэша', () => {
    expect(resolveApiRoot('https://api.x.ru/api/', at('localhost'))).toBe('https://api.x.ru/api')
    expect(resolveApiRoot('http://127.0.0.1:8809/api', at('localhost'))).toBe(
      'http://127.0.0.1:8809/api',
    )
  })
})
