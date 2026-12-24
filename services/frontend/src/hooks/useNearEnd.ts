import { useEffect, useRef } from 'react'

/**
 * Возвращает ref маркера конца списка. Пока маркер в пределах margin от видимой области
 * и enabled истинно, вызывается load. Наблюдатель пересоздаётся при смене version,
 * поэтому после догрузки короткого списка проверка выполняется повторно.
 */
export function useNearEnd<T extends Element>(
  load: () => void,
  enabled: boolean,
  version: unknown,
  margin = '300px',
) {
  const marker = useRef<T>(null)
  const latest = useRef(load)
  useEffect(() => {
    latest.current = load
  })
  useEffect(() => {
    const element = marker.current
    if (!enabled || !element || typeof IntersectionObserver === 'undefined') return
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) latest.current()
      },
      { rootMargin: margin },
    )
    observer.observe(element)
    return () => observer.disconnect()
  }, [enabled, version, margin])
  return marker
}
