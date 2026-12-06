import { useState, type FormEvent } from 'react'
import { api } from '../api'

export function LoginPage({ onSuccess }: { onSuccess: () => void }) {
  const [username, setUsername] = useState('knguyen')
  const [password, setPassword] = useState('analyst123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      await api.login(username.trim(), password)
      onSuccess()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-6xl items-center px-4 py-10">
      <div className="grid w-full overflow-hidden rounded-3xl border border-[var(--line)] bg-white shadow-[0_24px_60px_rgba(15,61,62,0.08)] lg:grid-cols-[1.1fr_0.9fr]">
        <section className="relative overflow-hidden bg-[var(--teal)] px-8 py-12 text-[#e8f2f0] sm:px-12">
          <div
            className="pointer-events-none absolute inset-0 opacity-30"
            style={{
              backgroundImage:
                'linear-gradient(135deg, transparent 0%, rgba(255,255,255,0.08) 40%, transparent 70%), radial-gradient(circle at 80% 20%, rgba(196,92,38,0.45), transparent 35%)',
            }}
          />
          <div className="relative">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-[#9fd0cb]">ERISA Recovery</p>
            <h1 className="display mt-4 max-w-md text-4xl font-bold leading-tight sm:text-5xl">
              Claims Desk
            </h1>
            <p className="mt-4 max-w-md text-base leading-relaxed text-[#cfe3e0]">
              Work the appeal clock first, then the dollars still owed. Sign in so every call, status change, and correction is tied to you.
            </p>
            <dl className="mt-10 grid gap-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-[#9fd0cb]">Appeal window</dt>
                <dd className="mt-1 text-lg font-semibold">180 days from denial receipt</dd>
              </div>
              <div>
                <dt className="text-[#9fd0cb]">Paid means</dt>
                <dd className="mt-1 text-lg font-semibold">Money arrived, not promised</dd>
              </div>
            </dl>
          </div>
        </section>

        <section className="px-8 py-12 sm:px-10">
          <h2 className="display text-3xl font-semibold text-[var(--teal)]">Sign in</h2>
          <p className="mt-2 text-sm text-[var(--muted)]">Demo analysts use password <code>analyst123</code>.</p>
          <form className="mt-8 space-y-4" onSubmit={handleSubmit}>
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Username</span>
              <input
                className="w-full rounded-xl border border-[var(--line)] bg-[#f7faf8] px-3 py-3 outline-none ring-[var(--teal-mid)] focus:ring-2"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                required
              />
            </label>
            <label className="block">
              <span className="mb-1 block text-sm font-medium">Password</span>
              <input
                type="password"
                className="w-full rounded-xl border border-[var(--line)] bg-[#f7faf8] px-3 py-3 outline-none ring-[var(--teal-mid)] focus:ring-2"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
            </label>
            {error ? <p className="rounded-lg bg-[#fdeceb] px-3 py-2 text-sm text-[var(--danger)]">{error}</p> : null}
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-[var(--teal)] px-4 py-3 font-semibold text-white transition hover:bg-[var(--teal-mid)] disabled:opacity-60"
            >
              {loading ? 'Signing in…' : 'Enter Claims Desk'}
            </button>
          </form>
          <p className="mt-6 text-xs leading-relaxed text-[var(--muted)]">
            Seeded users: knguyen, mchen, jalvarez, rpatel, tbrooks, admin.
          </p>
        </section>
      </div>
    </div>
  )
}
