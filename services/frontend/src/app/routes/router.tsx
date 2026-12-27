import { useCallback } from 'react'
import { z } from 'zod'
import {
  createRootRoute,
  lazyRouteComponent,
  createRoute,
  createRouter,
  Navigate,
  Outlet,
  useNavigate,
  useLocation,
  retainSearchParams,
  stripSearchParams,
} from '@tanstack/react-router'
import { AuthPage, useSession } from '@/features/auth'
import { CosmeticsWorkspacePage } from '@/features/cosmetics'
import { MainLayout } from '@/app/layouts/MainLayout'
import { Button } from '@/ui/primitives/Button'

function Shell() {
  const session = useSession()
  const path = useLocation({ select: (location) => location.pathname })
  const navigate = useNavigate()
  if (session.isPending)
    return (
      <p role="status" className="p-8 text-center">
        Загрузка…
      </p>
    )
  if (session.isError)
    return (
      <main className="grid min-h-dvh place-content-center gap-4 p-6">
        <p role="alert">{session.error.message}</p>
        <Button onClick={() => void session.refetch()}>Повторить</Button>
      </main>
    )
  const auth = path === '/login' || path === '/register'
  if (!session.data)
    return auth ? (
      <AuthPage
        registering={path === '/register'}
        onSwitch={() => void navigate({ to: path === '/register' ? '/login' : '/register' })}
      />
    ) : (
      <Navigate to="/login" replace />
    )
  if (auth || path === '/') return <Navigate to="/cosmetics" replace />
  return (
    <MainLayout name={session.data.first_name + ' ' + session.data.last_name}>
      <Outlet />
    </MainLayout>
  )
}

const root = createRootRoute({
  component: Shell,
  validateSearch: z.object({ workspace: z.string().optional().catch(undefined) }),
  search: { middlewares: [retainSearchParams(['workspace'])] },
  notFoundComponent: () => <Navigate to="/" replace />,
})
const cosmeticsRoute = createRoute({
  getParentRoute: () => root,
  path: '/cosmetics',
  component: function CosmeticsRoute() {
    const { workspace } = cosmeticsRoute.useSearch()
    const navigate = cosmeticsRoute.useNavigate()
    const select = useCallback(
      (uuid: string, replace = false) => void navigate({ search: { workspace: uuid }, replace }),
      [navigate],
    )
    return <CosmeticsWorkspacePage workspace={workspace} selectWorkspace={select} />
  },
})

const routeTree = root.addChildren([
  createRoute({ getParentRoute: () => root, path: '/' }),
  createRoute({
    getParentRoute: () => root,
    path: '/login',
    search: { middlewares: [stripSearchParams(['workspace'])] },
  }),
  createRoute({
    getParentRoute: () => root,
    path: '/register',
    search: { middlewares: [stripSearchParams(['workspace'])] },
  }),
  createRoute({
    getParentRoute: () => root,
    path: '/profile',
    component: lazyRouteComponent(() => import('@/features/profile'), 'ProfilePage'),
  }),
  createRoute({
    getParentRoute: () => root,
    path: '/integrations',
    component: lazyRouteComponent(() => import('@/features/integrations'), 'IntegrationsPage'),
  }),
  createRoute({
    getParentRoute: () => root,
    path: '/knowledge',
    validateSearch: z.object({ article: z.uuid().optional().catch(undefined) }),
    component: lazyRouteComponent(() => import('@/features/knowledge'), 'KnowledgePage'),
  }),
  cosmeticsRoute,
])
export const router = createRouter({ routeTree })

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}
