import { NavLink, Outlet, useLocation } from 'react-router-dom'
import type { User } from '../api'

const links = [
  { to: '/', label: 'Work queue', match: (path: string) => path === '/' },
  { to: '/claims', label: 'All claims', match: (path: string) => path === '/claims' },
  { to: '/dashboard', label: 'Recoveries', match: (path: string) => path.startsWith('/dashboard') },
  { to: '/import', label: 'Import', match: (path: string) => path.startsWith('/import') },
]

export function Layout({ user, onLogout }: { user: User; onLogout: () => void }) {
  const location = useLocation()
  return (
    <div className="min-h-screen">
      <header className="border-b border-[var(--line)] bg-[rgba(255,255,255,0.86)] backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <p className="display text-2xl font-bold tracking-tight text-[var(--teal)]">Claims Desk</p>
            <p className="text-sm text-[var(--muted)]">ERISA Recovery · analyst workspace</p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <nav className="flex flex-wrap gap-1 rounded-xl bg-[#e7eeeb] p-1">
              {links.map((link) => {
                const active = link.match(location.pathname)
                return (
                <NavLink
                  key={link.to}
                  to={link.to}
                  className={`rounded-lg px-3 py-2 text-sm font-medium transition ${
                    active ? 'bg-white text-[var(--teal)] shadow-sm' : 'text-[var(--muted)] hover:text-[var(--ink)]'
                  }`}
                >
                  {link.label}
                </NavLink>
                )
              })}
            </nav>
            <div className="flex items-center gap-3 border-l border-[var(--line)] pl-3">
              <div className="text-right">
                <p className="text-sm font-semibold">{user.full_name}</p>
                <p className="text-xs text-[var(--muted)]">@{user.username}</p>
              </div>
              <button
                type="button"
                onClick={onLogout}
                className="rounded-lg border border-[var(--line)] bg-white px-3 py-2 text-sm font-medium hover:bg-[#f7faf8]"
              >
                Sign out
              </button>
            </div>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <Outlet />
      </main>
    </div>
  )
}
