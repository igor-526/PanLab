import { Link } from '@tanstack/react-router'
import { BookOpen, Sparkles } from 'lucide-react'
import type { ReactNode } from 'react'
import { Logo } from '@/ui/Logo'

export function MainLayout({ name, children }: { name: string; children: ReactNode }) {
  const initials = name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => Array.from(part)[0])
    .join('')
    .toLocaleUpperCase('ru')
  return (
    <>
      <header className="sticky top-0 z-10 border-b bg-card pt-[env(safe-area-inset-top)]">
        <nav
          aria-label="Основная навигация"
          className="flex h-14 items-center gap-1 pr-[max(1rem,env(safe-area-inset-right))] pl-[max(1rem,env(safe-area-inset-left))] sm:h-16 sm:gap-3 sm:px-8"
        >
          <Link
            to="/cosmetics"
            aria-label="PanLab"
            className="flex min-h-11 min-w-11 shrink-0 items-center rounded-lg"
          >
            <Logo className="hidden sm:block" />
            <Logo compact className="sm:hidden" />
          </Link>
          <Link
            to="/cosmetics"
            className="inline-flex min-h-11 items-center gap-2 rounded-[10px] px-1.5 text-xs sm:text-sm font-semibold hover:bg-muted aria-[current=page]:bg-accent sm:min-h-10 sm:px-4"
          >
            <Sparkles className="hidden sm:block" aria-hidden size={18} strokeWidth={1.75} />{' '}
            Косметика
          </Link>
          <Link
            to="/knowledge"
            activeOptions={{ includeSearch: false }}
            className="inline-flex min-h-11 items-center gap-2 rounded-[10px] px-1.5 text-xs font-semibold hover:bg-muted aria-[current=page]:bg-accent sm:min-h-10 sm:px-4 sm:text-sm"
          >
            <BookOpen className="hidden sm:block" aria-hidden size={18} /> База знаний
          </Link>
          <Link
            to="/profile"
            aria-label={`Профиль, ${name}`}
            className="ml-auto flex min-h-11 min-w-11 items-center justify-center gap-3 rounded-full px-1.5 font-medium hover:bg-muted aria-[current=page]:bg-muted sm:pl-4"
          >
            <span className="hidden max-w-64 truncate sm:block">{name}</span>
            <span
              aria-hidden
              className="grid size-8 shrink-0 place-items-center rounded-full bg-accent text-xs font-semibold"
            >
              {initials}
            </span>
          </Link>
        </nav>
      </header>
      <main>{children}</main>
    </>
  )
}
