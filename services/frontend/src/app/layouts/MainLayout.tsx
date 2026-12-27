import { Link } from '@tanstack/react-router'
import { BookOpen, Sparkles, UserRound } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { ColumnSelections, WorkspaceSelector } from '@/features/cosmetics'
import { Logo } from '@/ui/Logo'

const sectionLink =
  'flex min-h-11 min-w-14 items-center justify-center gap-2 rounded-xl px-4 font-semibold hover:bg-muted aria-[current=page]:bg-accent md:min-h-10 md:rounded-[10px]'

export function MainLayout({ name, children }: { name: string; children: ReactNode }) {
  const columnSelections = useState<Record<string, string[] | undefined>>({})
  const initials = name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => Array.from(part)[0])
    .join('')
    .toLocaleUpperCase('ru')
  return (
    <div className="flex h-[calc(100dvh-env(safe-area-inset-bottom))] flex-col pt-[env(safe-area-inset-top)]">
      <nav
        aria-label="Основная навигация"
        className="order-last flex h-16 shrink-0 items-center justify-around gap-3 border-t bg-card pr-[max(1rem,env(safe-area-inset-right))] pl-[max(1rem,env(safe-area-inset-left))] md:order-first md:justify-start md:border-t-0 md:border-b md:px-8"
      >
        <Link
          to="/cosmetics"
          aria-label="PanLab"
          className="hidden min-h-11 shrink-0 items-center rounded-lg md:flex"
        >
          <Logo />
        </Link>
        <Link to="/cosmetics" activeOptions={{ includeSearch: false }} className={sectionLink}>
          <Sparkles aria-hidden size={20} strokeWidth={1.75} />
          <span className="sr-only md:not-sr-only">Косметика</span>
        </Link>
        <Link to="/knowledge" activeOptions={{ includeSearch: false }} className={sectionLink}>
          <BookOpen aria-hidden size={20} />
          <span className="sr-only md:not-sr-only">База знаний</span>
        </Link>
        <div className="ml-auto hidden md:block">
          <WorkspaceSelector />
        </div>
        <Link
          to="/profile"
          aria-label={`Профиль, ${name}`}
          className="flex min-h-11 min-w-14 items-center justify-center gap-3 rounded-xl px-4 font-medium hover:bg-muted aria-[current=page]:bg-accent md:min-w-0 md:rounded-full md:pr-1.5 md:aria-[current=page]:bg-muted"
        >
          <UserRound aria-hidden size={20} className="md:hidden" />
          <span className="hidden max-w-64 truncate md:block">{name}</span>
          <span
            aria-hidden
            className="hidden size-8 shrink-0 place-items-center rounded-full bg-accent text-xs font-semibold md:grid"
          >
            {initials}
          </span>
        </Link>
      </nav>
      <main className="min-h-0 flex-1 overflow-auto">
        <ColumnSelections value={columnSelections}>{children}</ColumnSelections>
      </main>
    </div>
  )
}
